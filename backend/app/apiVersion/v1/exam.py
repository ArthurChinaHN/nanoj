from flask import request
from flask_restx import Resource, Namespace, fields, reqparse
from werkzeug.datastructures import FileStorage
from ...models.exam import ExamPaper, Institution, ExamLevel, Language, ExamQuestion, QuestionImage, QuestionOption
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
parser.add_argument('question_image[]', action='append',type=FileStorage, location='files', help='题干图片文件')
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
    @ns.expect(parser)
    def post(self):
        """向指定试卷插入一道题及其所有选项"""
        from app.utils.imgToBase64 import file_storage_to_base64, process_multiple_files
        
        args = parser.parse_args()
       
        # 检查每个表的查询结果
        institution = Institution.query.filter_by(institution_code=args['institution_code']).first()
        level = ExamLevel.query.filter_by(level_number=args['level_number']).first() 
        language = Language.query.filter_by(language_code=args['language_code']).first()

        print(f"机构查询结果: {institution}")
        print(f"级别查询结果: {level}")
        print(f"语言查询结果: {language}")

        #----------------------------

        # 1. 查找试卷（保持不变）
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

        try:
            # 2. 创建题目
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
                knowledge_points=args.get('knowledge_points')
            )
            db.session.add(question)
            db.session.flush()

            # 3. 处理题干图片（明确指定顺序）
            question_image_files = args.get('question_image[]', [])
            # 确保获取到的是文件列表，即使只有一个文件
            if not isinstance(question_image_files, list):
                question_image_files = [question_image_files]

            successful_image_count = 0
            if question_image_files and any(question_image_files):
                for index, image_file in enumerate(question_image_files, start=1): # 使用 start=1 使索引从1开始
                    if image_file and isinstance(image_file, FileStorage) and image_file.filename != '':
                        try:
                            image_base64 = file_storage_to_base64(image_file)
                            if image_base64:
                                question_image = QuestionImage(
                                    question_id=question.question_id,
                                    image_base64=image_base64,
                                    image_order=index  # 关键修改：直接使用从1开始的循环索引作为顺序号
                                )
                                db.session.add(question_image)
                                successful_image_count += 1
                        except Exception as e:
                            print(f"Error processing image at index {index}: {str(e)}")

            # 4. 处理选项（修复选项图片处理）
            option_labels = args.get('option_label[]', []) or []
            option_texts = args.get('option_text[]', []) or []
            is_corrects = args.get('is_correct[]', []) or []
            option_image_files = args.get('img_option_image[]', []) or []
            
            # 处理选项图片
            option_images_base64 = process_multiple_files(option_image_files)
            
            for i in range(len(option_labels)):
                # 处理选项正确性
                current_is_correct = False
                if i < len(is_corrects) and is_corrects[i] is not None:
                    current_is_correct_str = str(is_corrects[i]).lower()
                    current_is_correct = current_is_correct_str in ['true', 'on', '1', 'yes']

                # 获取对应选项的图片
                option_image_base64 = option_images_base64[i] if i < len(option_images_base64) else None

                option = QuestionOption(
                    question_id=question.question_id,
                    option_label=option_labels[i],
                    option_text=option_texts[i] if i < len(option_texts) else '',
                    is_correct=current_is_correct,
                    image_base64=option_image_base64,
                    sort_order=i
                )
                db.session.add(option)

            db.session.commit()
            return {'msg': '题目和选项添加成功', 'question_id': question.question_id}, 201

        except Exception as e:
            db.session.rollback()
            return {'msg': f'服务器错误: {str(e)}'}, 500