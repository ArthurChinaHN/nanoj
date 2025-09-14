from flask import request, jsonify
from flask_restx import Resource, Namespace,fields
from app.models.exam import Institution, ExamLevel, Language, ExamPaper
from app.extensions import db
from datetime import datetime

ns = Namespace('exam2', description='考试相关操作2')

# 定义请求数据模型
exam_paper_model = ns.model('ExamPaper', {
    'institution_code': fields.String(required=True),
    'level_number': fields.Integer(required=True),
    'language_code': fields.String(required=True),
    'paper_code': fields.String(required=True),
    'title': fields.String(required=True),
    'exam_year': fields.Integer(required=True),
    'exam_month': fields.Integer(required=True),
    'total_score': fields.Float(required=True),
    'question_count': fields.Integer(required=True),
    'time_limit': fields.Integer,
    'version': fields.String,
    'create_if_not_exists': fields.Boolean(default=False)  # 是否自动创建不存在的关联记录
})

@ns.route('/create_paper')
class CreateExamPaper(Resource):
    @ns.expect(exam_paper_model)
    def post(self):
        """创建一张新试卷（可自动创建关联记录）"""
        data = request.get_json()
        
        try:
            # 1. 处理机构
            institution = Institution.query.filter_by(
                institution_code=data['institution_code']
            ).first()
            
            if not institution:
                if data.get('create_if_not_exists'):
                    institution = Institution(
                        institution_code=data['institution_code'],
                        institution_name=f"机构-{data['institution_code']}",
                        created_at=datetime.now(),
                        updated_at=datetime.now()
                    )
                    db.session.add(institution)
                else:
                    return {'msg': f"机构代码 {data['institution_code']} 不存在"}, 404
            
            # 2. 处理考试级别
            exam_level = ExamLevel.query.filter_by(
                level_number=data['level_number'],
                institution_id=institution.institution_id
            ).first()
            
            if not exam_level:
                if data.get('create_if_not_exists'):
                    exam_level = ExamLevel(
                        institution_id=institution.institution_id,
                        level_name=f"级别-{data['level_number']}",
                        level_number=data['level_number'],
                        created_at=datetime.now()
                    )
                    db.session.add(exam_level)
                else:
                    return {'msg': f"级别 {data['level_number']} 不存在"}, 404
            
            # 3. 处理语言
            language = Language.query.filter_by(
                language_code=data['language_code']
            ).first()
            
            if not language:
                if data.get('create_if_not_exists'):
                    language = Language(
                        language_code=data['language_code'],
                        language_name=f"语言-{data['language_code']}",
                        created_at=datetime.now()
                    )
                    db.session.add(language)
                else:
                    return {'msg': f"语言代码 {data['language_code']} 不存在"}, 404
            
            # 4. 创建试卷
            new_paper = ExamPaper(
                institution_id=institution.institution_id,
                level_id=exam_level.level_id,
                language_id=language.language_id,
                paper_code=data['paper_code'],
                title=data['title'],
                exam_year=data['exam_year'],
                exam_month=data['exam_month'],
                total_score=data['total_score'],
                question_count=data['question_count'],
                time_limit=data.get('time_limit'),
                version=data.get('version'),
                is_active=True,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            
            db.session.add(new_paper)
            db.session.commit()
            
            return {
                'msg': '试卷创建成功',
                'paper_id': new_paper.paper_id,
                'institution_id': institution.institution_id,
                'level_id': exam_level.level_id,
                'language_id': language.language_id
            }, 201
            
        except Exception as e:
            db.session.rollback()
            return {'msg': f'服务器错误: {str(e)}'}, 500