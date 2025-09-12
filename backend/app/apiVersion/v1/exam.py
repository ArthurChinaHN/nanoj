from flask import request
from flask_restx import Resource, Namespace, fields
from ...models.exam import ExamPaper, Institution, ExamLevel, Language, ExamQuestion, QuestionOption
from ...extensions import db

ns = Namespace('exam', description='考试相关操作')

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
    'is_correct': fields.Boolean(required=True, description='是否为正确答案')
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
                    "is_correct": o.is_correct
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
    @ns.expect(add_question_with_options_model)
    def post(self):
        """
        向指定试卷插入一道题及其所有选项（支持题干和选项图片base64存储）
        """
        data = request.json
        # 1. 查找试卷
        paper = ExamPaper.query.\
            join(Institution).\
            join(ExamLevel).\
            join(Language).\
            filter(
                Institution.institution_code == data.get('institution_code'),
                ExamLevel.level_number == data.get('level_number'),
                Language.language_code == data.get('language_code'),
                ExamPaper.exam_year == data.get('exam_year'),
                ExamPaper.exam_month == data.get('exam_month')
            ).first()
        if not paper:
            return {'msg': '试卷不存在'}, 404

        # 2. 插入题目，支持题干图片base64
        question = ExamQuestion(
            paper_id=paper.paper_id,
            question_number=data.get('question_number'),
            question_type=data.get('question_type'),
            content_text=data.get('content_text'),
            content_html=data.get('content_html'),
            score=data.get('score'),
            difficulty=data.get('difficulty'),
            standard_answer=data.get('standard_answer'),
            answer_analysis=data.get('answer_analysis'),
            knowledge_points=data.get('knowledge_points'),
            image_base64=data.get('image_base64')  # 新增题干图片base64
        )
        db.session.add(question)
        db.session.flush()  # 获取question_id

        # 3. 插入选项，支持选项图片base64
        options = data.get('options', [])
        for opt in options:
            option = QuestionOption(
                question_id=question.question_id,
                option_label=opt.get('option_label'),
                option_text=opt.get('option_text'),
                is_correct=opt.get('is_correct', False),
                image_base64=opt.get('image_base64')  # 新增选项图片base64
            )
            db.session.add(option)

        db.session.commit()
        return {'msg': '题目和选项添加成功', 'question_id': question.question_id}, 201



