from flask_restx import Resource, Namespace, fields
from ...models.exam import ExamPaper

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

@ns.route('/baseinfo/<int:exam_id>')
class ExamBaseInfo(Resource):
    @ns.marshal_with(exam_base_model)
    def get(self, exam_id):
        """查询考试基础信息"""
        exam = ExamPaper.query.get(exam_id)
        if not exam:
            ns.abort(404, '考试不存在')
        return exam