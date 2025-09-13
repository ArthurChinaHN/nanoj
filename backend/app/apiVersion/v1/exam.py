from flask import request
from flask_restx import Resource, Namespace, fields, reqparse
from werkzeug.datastructures import FileStorage
from ...models.exam import ExamPaper, Institution, ExamLevel, Language, ExamQuestion, QuestionOption
from ...extensions import db

ns = Namespace('exam', description='考试相关操作')

# 创建请求解析器用于处理文件上传和表单数据
parser = reqparse.RequestParser()
parser.add_argument('institution_code', type=str, required=True, location='form', help='机构代码不能为空')
parser.add_argument('level_number', type=int, required=True, location='form', help='等级编号不能为空')
parser.add_argument('language_code', type=str, required=True, location='form', help='语言代码不能为空')
parser.add_argument('exam_year', type=int, required=True, location='form', help='考试年份不能为空')
parser.add_argument('exam_month', type=int, required=True, location='form', help='考试月份不能为空')
parser.add_argument('question_number', type=int, required=True, location='form', help='题目编号不能为空')
parser.add_argument('question_type', type=str, required=True, location='form', help='题目类型不能为空')
parser.add_argument('content_text', type=str, required=True, location='form', help='题目内容文本不能为空')
parser.add_argument('content_html', type=str, location='form')
parser.add_argument('score', type=float, required=True, location='form', help='题目分数不能为空')
parser.add_argument('difficulty', type=int, location='form')
parser.add_argument('standard_answer', type=str, location='form')
parser.add_argument('answer_analysis', type=str, location='form')
parser.add_argument('knowledge_points', type=str, location='form')
parser.add_argument('question_image[]', type=FileStorage, location='files', help='题干图片文件')
parser.add_argument('option_label[]', action='append', location='form', help='选项标签数组')
parser.add_argument('option_text[]', action='append', location='form', help='选项文本数组')
parser.add_argument('is_correct[]', action='append', location='form', help='选项正确性数组')
parser.add_argument('img_option_image[]',type=FileStorage, action='append', location='files', help='选项图片文件')

exam_base_model = ns.model('ExamPaper', {
    'id': fields.Integer(description='考试ID'),
    'title': fields.String(description='考试名称'),
    'total_score': fields.Integer(description='总分'),
    'question_count': fields.Integer(description='题目数'),
    'exam_level': fields.String(description='考试等级'),
    'exam_type': fields.String(description='考试类型'),
    'create_time': fields.String(description='创建时间'),
    'update_time': fields.String(description='更新时间'),
})

# 定义用于Swagger的请求体模型
question_option_model = ns.model('QuestionOption', {
    'option_label': fields.String(required=True, description='选项标签'),
    'option_text': fields.String(required=True, description='选项内容'),
    'is_correct': fields.Boolean(required=True, description='是否为正确答案'),
    'image_base64': fields.String(description='选项图片Base64编码')
})

add_question_with_options_model = ns.model('AddQuestionWithOptions', {
    'institution_code': fields.String(required=True),
    'level_number': fields.Integer(required=True),
    'language_code': fields.String(required=True),
    'exam_year': fields.Integer(required=True),
    'exam_month': fields.Integer(required=True),
    'question_number': fields.Integer(required=True),
    'question_type': fields.String(required=True),
    'content_text': fields.String(required=True),
    'content_html': fields.String,
    'score': fields.Float(required=True),
    'difficulty': fields.Integer,
    'standard_answer': fields.String,
    'answer_analysis': fields.String,
    'knowledge_points': fields.String,
    'question_image_base64': fields.String(description='题干图片Base64编码'),
    'options': fields.List(fields.Nested(question_option_model), required=True)
})

@ns.route('/baseinfo/<int:exam_id>')
class ExamBaseInfo(Resource):
    @ns.marshal_with(exam_base_model)
    def get(self, exam_id):
        """查询考试基础信息"""
        exam = ExamPaper.query.get(exam_id)
        if not exam:
            ns.abort(404, '考试不存在')
        return exam

@ns.route('/detail')
class ExamDetail(Resource):
    def get(self):
        institution_code = request.args.get('institution_code')
        level_number = request.args.get('level_number', type=int)
        language_code = request.args.get('language_code')
        exam_year = request.args.get('exam_year', type=int)
        exam_month = request.args.get('exam_month', type=int)

        paper = ExamPaper.query.\
            join(Institution).\
            join(ExamLevel).\
            join(Language).\
            filter(
                Institution.institution_code == institution_code,
                ExamLevel.level_number == level_number,
                Language.language_code == language_code,
                ExamPaper.exam_year == exam_year,
                ExamPaper.exam_month == exam_month
            ).first()
        if not paper:
            ns.abort(404, '试卷不存在')

        questions = []
        for q in paper.questions:
            options = [
                {
                    "option_id": o.option_id,
                    "option_label": o.option_label,
                    "option_text": o.option_text,
                    "is_correct": o.is_correct,
                    "image_base64": o.image_base64  # 返回选项图片Base64
                }
                for o in q.options
            ]
            questions.append({
                "question_id": q.question_id,
                "question_number": q.question_number,
                "question_type": q.question_type,
                "content_text": q.content_text,
                "score": float(q.score),
                "difficulty": q.difficulty,
                "standard_answer": q.standard_answer,
                "answer_analysis": q.answer_analysis,
                "image_base64": q.image_base64,  # 返回题干图片Base64
                "options": options
            })

        return {
            "paper_id": paper.paper_id,
            "title": paper.title,
            "exam_year": paper.exam_year,
            "exam_month": paper.exam_month,
            "institution_name": paper.institution.institution_name,
            "level_name": paper.level.level_name,
            "language_name": paper.language.language_name,
            "questions": questions
        }

@ns.route('/add_question_with_options')
class AddQuestionWithOptions(Resource):
    @ns.expect(parser)  # 使用parser而不是模型
    def post(self):
        """
        向指定试卷插入一道题及其所有选项（支持题干和选项图片base64存储）
        注意：前端需要以multipart/form-data格式发送数据
        """
        args = parser.parse_args()

        print(args)  # 调试输出，查看解析后的参数
        
        # 1. 查找试卷
        paper = ExamPaper.query.\
            join(Institution).\
            join(ExamLevel).\
            join(Language).\
            filter(
                Institution.institution_code == args.get('institution_code'),
                ExamLevel.level_number == args.get('level_number'),
                Language.language_code == args.get('language_code'),
                ExamPaper.exam_year == args.get('exam_year'),
                ExamPaper.exam_month == args.get('exam_month')
            ).first()
        if not paper:
            return {'msg': '试卷不存在'}, 404

        # 2. 插入题目，支持题干图片base64
        question = ExamQuestion(
            paper_id=paper.paper_id,
            question_number=args.get('question_number'),
            question_type=args.get('question_type'),
            content_text=args.get('content_text'),
            content_html=args.get('content_html'),
            score=args.get('score'),
            difficulty=args.get('difficulty'),
            standard_answer=args.get('standard_answer'),
            answer_analysis=args.get('answer_analysis'),
            knowledge_points=args.get('knowledge_points'),
            image_base64=args.get('question_image[]')  # 题干图片base64
        )
        db.session.add(question)
        db.session.flush()  # 获取question_id

        # 3. 插入选项，支持选项图片base64
        option_labels = args.get('option_label[]', []) or []
        option_texts = args.get('option_text[]', []) or []
        is_corrects = args.get('is_correct[]', []) or []  # 确保 is_corrects 是列表，不是 None
        option_images = args.get('img_option_image[]', []) or []
        
        # 在循环中安全地访问数组元素
        for i in range(len(option_labels)):
            # 获取当前索引下的选项正确性标志，如果索引超出 is_corrects 数组范围，则默认为 False
            current_is_correct = False
            if i < len(is_corrects) and is_corrects[i] is not None:
                # 将字符串转换为布尔值，支持 'on', 'true', '1' 等常见表示真值的形式
                current_is_correct_str = str(is_corrects[i]).lower()
                current_is_correct = current_is_correct_str in ['true', 'on', '1', 'yes']

            option = QuestionOption(
                question_id=question.question_id,
                option_label=option_labels[i],
                option_text=option_texts[i] if i < len(option_texts) else '',
                is_correct=current_is_correct,  # 使用安全处理后的布尔值
                image_base64=option_images[i] if i < len(option_images) else None
            )
            db.session.add(option)

        db.session.commit()
        return {'msg': '题目和选项添加成功', 'question_id': question.question_id}, 201