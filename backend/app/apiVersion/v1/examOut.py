from flask import request, jsonify
from flask_restx import Resource, Namespace,fields
from app.models.exam import Institution, ExamLevel, Language, ExamPaper
from app.extensions import db
from datetime import datetime
from ...models.exam import ExamPaper, ExamQuestion, QuestionOption

ns = Namespace('examOut', description='试题读取相关操作')

# 首先定义选项模型
option_full_model = ns.model('QuestionOptionFull', {
    'option_id': fields.Integer(description='选项ID'),
    'option_label': fields.String(required=True, description='选项标签（A/B/C/D）'),
    'option_text': fields.String(required=True, description='选项内容'),
    'is_correct': fields.Boolean(description='是否为正确答案'),
    'image_base64': fields.String(description='选项图片Base64编码')
})

# 然后定义题目模型，并嵌套选项模型[6,7](@ref)
question_full_model = ns.model('ExamQuestionFull', {
    'question_id': fields.Integer(description='题目ID'),
    'question_number': fields.Integer(description='题目序号'),
    'question_type': fields.String(description='题目类型'),
    'content_text': fields.String(description='题干文本'),
    'score': fields.Float(description='题目分值'),
    'difficulty': fields.Integer(description='难度等级'),
    'standard_answer': fields.String(description='标准答案'),
    'answer_analysis': fields.String(description='答案解析'),
    'image_base64': fields.String(description='题干图片Base64编码'),
    'options': fields.List(fields.Nested(option_full_model), description='选项列表')
})

# 最后定义完整的试卷响应模型
exam_full_detail_model = ns.model('ExamFullDetail', {
    'paper_id': fields.Integer(description='试卷ID'),
    'title': fields.String(description='试卷标题'),
    'exam_year': fields.Integer(description='考试年份'),
    'exam_month': fields.Integer(description='考试月份'),
    'institution_name': fields.String(description='机构名称'),
    'level_name': fields.String(description='等级名称'),
    'language_name': fields.String(description='语言名称'),
    'questions': fields.List(fields.Nested(question_full_model), description='题目列表')
})

@ns.route('/<int:paper_id>/full_detail')
class ExamFullDetail(Resource):
    @ns.doc('获取试卷完整详情')
    @ns.response(404, '试卷未找到')
    @ns.marshal_with(exam_full_detail_model) # 使用marshal_with自动格式化输出[7](@ref)
    def get(self, paper_id):
        """根据试卷ID获取完整详情（包含题目、选项及图片）"""
        # 查询试卷，并关联加载题目和选项，使用懒加载或joinedload优化查询
        paper = ExamPaper.query.\
            options(db.joinedload(ExamPaper.questions).\
                    joinedload(ExamQuestion.options)).\
            filter(ExamPaper.paper_id == paper_id).\
            first_or_404(description="该试卷不存在")
        
        # 如果模型中没有直接关联Institution等，需要单独加载
        # institution = paper.institution  # 假设关系已定义

        # 组织响应数据
        result = {
            "paper_id": paper.paper_id,
            "title": paper.title,
            "exam_year": paper.exam_year,
            "exam_month": paper.exam_month,
            "institution_name": paper.institution.institution_name, # 根据实际关系调整
            "level_name": paper.level.level_name,
            "language_name": paper.language.language_name,
            "questions": []
        }

        for question in paper.questions:
            # 对每个题目，按选项标签排序（A,B,C,D）
            sorted_options = sorted(
                [opt for opt in question.options if opt.option_label in ['A','B','C','D']],
                key=lambda x: x.option_label
            )
            question_data = {
                "question_id": question.question_id,
                "question_number": question.question_number,
                "question_type": question.question_type,
                "content_text": question.content_text,
                "score": question.score,
                "difficulty": question.difficulty,
                "standard_answer": question.standard_answer,
                "answer_analysis": question.answer_analysis or "",
                "image_base64": question.image_base64 or "", # 直接使用数据库存储的Base64字符串
                "options": []
            }
            for option in sorted_options:
                option_data = {
                    "option_id": option.option_id,
                    "option_label": option.option_label,
                    "option_text": option.option_text,
                    "is_correct": option.is_correct,
                    "image_base64": option.image_base64 or "" # 直接使用数据库存储的Base64字符串
                }
                question_data["options"].append(option_data)
            
            result["questions"].append(question_data)

        return result