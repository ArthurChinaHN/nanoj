from flask import request
from flask_restx import Resource, Namespace, fields, reqparse
from werkzeug.datastructures import FileStorage
from ...models.exam import ExamPaper, Institution, ExamLevel, Language, ExamQuestion, QuestionImage, QuestionOption
from ...extensions import db
import re
import traceback
from datetime import datetime


ns = Namespace('exam', description='考试相关操作')

# 自定义解析带有索引的表单数据
def parse_indexed_form_data():
    """解析带有索引的表单数据，包含详细日志打印"""
    try:
        print(f"\n[{datetime.now()}] 开始解析表单数据")
        print("=== 收到的文件列表 ===")
        for file in request.files.values():
            print(f"字段名: {file.name}, 文件名: {file.filename}, 大小: {file.content_length}, 是否有数据: {file.filename != ''}")
        
        print("\n=== 收到的表单字段 ===")
        form_data = request.form.to_dict(flat=False)
        for key, value in form_data.items():
            print(f"{key}: {value}")

        data = {
            'institution_code': request.form.get('institution_code'),
            'level_number': int(request.form.get('level_number')) if request.form.get('level_number') else None,
            'language_code': request.form.get('language_code'),
            'exam_year': int(request.form.get('exam_year')) if request.form.get('exam_year') else None,
            'exam_month': int(request.form.get('exam_month')) if request.form.get('exam_month') else None,
            'combined_level_number': request.form.get('exam[level_number]'),
            'questions': {}
        }
        print(f"\n[{datetime.now()}] 基础参数解析结果: {data}")

        # 提取所有题目索引
        question_indices = set()
        pattern = re.compile(r'questions\[(\d+)\]\[.*\]')
        for key in request.form.keys():
            match = pattern.match(key)
            if match:
                idx = int(match.group(1))
                question_indices.add(idx)
                print(f"发现题目索引: {idx}")
        
        # 解析带索引的题目
        for idx in question_indices:
            question_data = {
                'question_number': int(request.form.get('question_number')) if request.form.get('question_number') else None,
                'question_type': request.form.get('question_type'),
                'content_text': request.form.get('content_text'),
                'content_html': request.form.get('content_html'),
                'score': float(request.form.get('score')) if request.form.get('score') else None,
                'difficulty': int(request.form.get('difficulty')) if request.form.get('difficulty') else None,
                'standard_answer': request.form.get('standard_answer'),
                'answer_analysis': request.form.get('answer_analysis'),
                'knowledge_points': request.form.get('knowledge_points'),
                'options': {
                    'labels': request.form.getlist(f'questions[{idx}][option_label][]'),
                    'texts': request.form.getlist(f'questions[{idx}][option_text][]'),
                    'is_correct': request.form.getlist(f'questions[{idx}][is_correct][]'),
                    'text_extras': request.form.getlist(f'questions[{idx}][option_text_extra][]')
                },
                'images': {
                    'question_images': [],
                    'option_images': [],
                    'option_image_extras': []
                }
            }
            data['questions'][idx] = question_data
            print(f"\n[{datetime.now()}] 解析题目 {idx} 数据: {question_data}")

        # 兼容处理顶级题目
        if not data['questions']:
            has_top_level_question = any(key.startswith('question_') for key in request.form.keys())
            if has_top_level_question:
                question_data = {
                    'question_number': int(request.form.get('question_number')) if request.form.get('question_number') else None,
                    'question_type': request.form.get('question_type'),
                    'content_text': request.form.get('content_text'),
                    'content_html': request.form.get('content_html'),
                    'score': float(request.form.get('score')) if request.form.get('score') else None,
                    'difficulty': int(request.form.get('difficulty')) if request.form.get('difficulty') else None,
                    'standard_answer': request.form.get('standard_answer'),
                    'answer_analysis': request.form.get('answer_analysis'),
                    'knowledge_points': request.form.get('knowledge_points'),
                    'options': {
                        'labels': request.form.getlist('option_label[]'),
                        'texts': request.form.getlist('option_text[]'),
                        'is_correct': request.form.getlist('is_correct[]'),
                        'text_extras': request.form.getlist('option_text_extra[]')
                    },
                    'images': {
                        'question_images': [],
                        'option_images': [],
                        'option_image_extras': []
                    }
                }
                data['questions'][0] = question_data
                print(f"\n[{datetime.now()}] 解析顶级题目数据: {question_data}")

        # 解析图片文件
        for file in request.files.values():
            if not file or file.filename.strip() == '':
                continue
            file_name = file.name
            print(f"\n[{datetime.now()}] 处理图片: 字段名={file_name}, 文件名={file.filename}")

            # 匹配题干图片
            q_img_match = re.match(r'questions\[(\d+)\]\[question_image\]\[\]', file_name)
            if q_img_match:
                idx = int(q_img_match.group(1))
                if idx in data['questions']:
                    data['questions'][idx]['images']['question_images'].append(file)
                    print(f"✅ 捕获题干图片: 题目{idx}")
                continue

            # 匹配旧选项图片
            old_opt_match = re.match(r'questions\[(\d+)\]\[img_option_image\]\[\]', file_name)
            if old_opt_match:
                idx = int(old_opt_match.group(1))
                if idx in data['questions']:
                    data['questions'][idx]['images']['option_images'].append(file)
                    print(f"✅ 捕获旧选项图片: 题目{idx}")
                continue

            # 匹配新选项图片（option_image_extra）
            new_opt_match = re.match(r'questions\[(\d+)\]\[option_image_extra\]\[\]', file_name)
            if new_opt_match:
                idx = int(new_opt_match.group(1))
                if idx in data['questions']:
                    data['questions'][idx]['images']['option_image_extras'].append(file)
                    print(f"✅ 捕获新选项图片(option_image_extra): 题目{idx}")
                continue

            # 顶级图片字段
            if file_name == 'option_image_extra[]' and 0 in data['questions']:
                data['questions'][0]['images']['option_image_extras'].append(file)
                print(f"✅ 捕获顶级新选项图片")
                continue

            print(f"❌ 未匹配的图片字段: {file_name}")

        print(f"\n[{datetime.now()}] 数据解析完成: {data}")
        return data
    except Exception as e:
        error_msg = f"解析数据错误: {str(e)}\n{traceback.format_exc()}"
        print(f"\n[{datetime.now()}] {error_msg}")
        raise

# 模型定义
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
        try:
            print(f"\n[{datetime.now()}] 查询考试基础信息: exam_id={exam_id}")
            exam = ExamPaper.query.get(exam_id)
            if not exam:
                print(f"[{datetime.now()}] 考试不存在: exam_id={exam_id}")
                ns.abort(404, '考试不存在')
            print(f"[{datetime.now()}] 考试信息查询成功: {exam}")
            return exam
        except Exception as e:
            error_msg = f"查询考试信息错误: {str(e)}\n{traceback.format_exc()}"
            print(f"[{datetime.now()}] {error_msg}")
            ns.abort(500, error_msg)

@ns.route('/detail')
class ExamDetail(Resource):
    def get(self):
        try:
            params = {
                'institution_code': request.args.get('institution_code'),
                'level_number': request.args.get('level_number', type=int),
                'language_code': request.args.get('language_code'),
                'exam_year': request.args.get('exam_year', type=int),
                'exam_month': request.args.get('exam_month', type=int)
            }
            print(f"\n[{datetime.now()}] 查询试卷详情: {params}")

            paper = ExamPaper.query.\
                join(Institution).\
                join(ExamLevel).\
                join(Language).\
                filter(
                    Institution.institution_code == params['institution_code'],
                    ExamLevel.level_number == params['level_number'],
                    Language.language_code == params['language_code'],
                    ExamPaper.exam_year == params['exam_year'],
                    ExamPaper.exam_month == params['exam_month']
                ).first()
            
            if not paper:
                print(f"[{datetime.now()}] 试卷不存在: {params}")
                ns.abort(404, '试卷不存在')

            print(f"[{datetime.now()}] 找到试卷: paper_id={paper.paper_id}, 开始组装详情数据")
            questions = []
            for q in paper.questions:
                options = [
                    {
                        "option_id": o.option_id,
                        "option_label": o.option_label,
                        "option_text": o.option_text,
                        "is_correct": o.is_correct,
                        "image_base64": "存在" if o.image_base64 else "不存在"  # 日志中不打印完整Base64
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
                    "image_base64": "存在" if q.image_base64 else "不存在",
                    "options": options
                })

            result = {
                "paper_id": paper.paper_id,
                "title": paper.title,
                "exam_year": paper.exam_year,
                "exam_month": paper.exam_month,
                "institution_name": paper.institution.institution_name,
                "level_name": paper.level.level_name,
                "language_name": paper.language.language_name,
                "questions": questions
            }
            print(f"[{datetime.now()}] 试卷详情组装完成，共 {len(questions)} 道题")
            return result
        except Exception as e:
            error_msg = f"查询试卷详情错误: {str(e)}\n{traceback.format_exc()}"
            print(f"[{datetime.now()}] {error_msg}")
            ns.abort(500, error_msg)

@ns.route('/add_question_with_options')
class AddQuestionWithOptions(Resource):
    def post(self):
        """向指定试卷插入题目及其选项（含详细日志）"""
        from app.utils.imgToBase64 import file_storage_to_base64, process_multiple_files
        
        try:
            print(f"\n[{datetime.now()}] 开始处理添加题目请求")
            data = parse_indexed_form_data()
            
            # 基础参数校验
            required_fields = ['institution_code', 'level_number', 'language_code', 'exam_year', 'exam_month']
            for field in required_fields:
                if not data.get(field):
                    error_msg = f"{field} 不能为空"
                    print(f"[{datetime.now()}] 校验失败: {error_msg}")
                    return {'msg': error_msg}, 400
            if not data.get('questions'):
                error_msg = '至少需要一个题目'
                print(f"[{datetime.now()}] 校验失败: {error_msg}")
                return {'msg': error_msg}, 400

            # 数据库查询
            print(f"\n[{datetime.now()}] 开始查询关联数据: {data}")
            institution = Institution.query.filter_by(institution_code=data['institution_code']).first()
            level = ExamLevel.query.filter_by(level_number=data['level_number']).first() 
            language = Language.query.filter_by(language_code=data['language_code']).first()
            
            print(f"[{datetime.now()}] 关联数据查询结果: "
                  f"institution={'存在' if institution else '不存在'}, "
                  f"level={'存在' if level else '不存在'}, "
                  f"language={'存在' if language else '不存在'}")

            if not institution:
                error_msg = f'机构 {data["institution_code"]} 不存在'
                print(f"[{datetime.now()}] 错误: {error_msg}")
                return {'msg': error_msg}, 404
            if not level:
                error_msg = f'级别 {data["level_number"]} 不存在'
                print(f"[{datetime.now()}] 错误: {error_msg}")
                return {'msg': error_msg}, 404
            if not language:
                error_msg = f'语言 {data["language_code"]} 不存在'
                print(f"[{datetime.now()}] 错误: {error_msg}")
                return {'msg': error_msg}, 404

            paper = ExamPaper.query.\
                join(Institution).join(ExamLevel).join(Language).\
                filter(
                    Institution.institution_code == data['institution_code'],
                    ExamLevel.level_number == data['level_number'],
                    Language.language_code == data['language_code'],
                    ExamPaper.exam_year == data['exam_year'],
                    ExamPaper.exam_month == data['exam_month']
                ).first()
            
            if not paper:
                error_msg = '试卷不存在'
                print(f"[{datetime.now()}] 错误: {error_msg}")
                return {'msg': error_msg}, 404
            print(f"[{datetime.now()}] 找到试卷: paper_id={paper.paper_id}")

            try:
                added_question_ids = []
                for question_idx, question_data in data['questions'].items():
                    print(f"\n[{datetime.now()}] 开始处理题目 {question_idx}")
                    # 创建题目
                    question = ExamQuestion(
                        paper_id=paper.paper_id,
                        question_number=question_data['question_number'],
                        question_type=question_data['question_type'],
                        content_text=question_data['content_text'],
                        content_html=question_data['content_html'],
                        score=question_data['score'],
                        difficulty=question_data['difficulty'],
                        standard_answer=question_data['standard_answer'],
                        answer_analysis=question_data['answer_analysis'],
                        knowledge_points=question_data['knowledge_points']
                    )
                    db.session.add(question)
                    db.session.flush()
                    added_question_ids.append(question.question_id)
                    print(f"[{datetime.now()}] 创建题目成功: question_id={question.question_id}")

                    # 处理题干图片
                    question_images = question_data['images']['question_images']
                    print(f"[{datetime.now()}] 开始处理题干图片，共 {len(question_images)} 张")
                    for img_idx, img_file in enumerate(question_images, 1):
                        if img_file and img_file.filename != '':
                            try:
                                print(f"[{datetime.now()}] 处理题干图片 {img_idx}: {img_file.filename}")
                                image_base64 = file_storage_to_base64(img_file)
                                if image_base64:
                                    print(f"[{datetime.now()}] 图片转换成功，长度: {len(image_base64)}")
                                    question_image = QuestionImage(
                                        question_id=question.question_id,
                                        image_base64=image_base64,
                                        image_order=img_idx
                                    )
                                    db.session.add(question_image)
                                    print(f"[{datetime.now()}] 题干图片 {img_idx} 已添加到会话")
                                else:
                                    print(f"[{datetime.now()}] 图片转换失败: {img_file.filename}")
                            except Exception as e:
                                print(f"[{datetime.now()}] 处理题干图片 {img_idx} 错误: {str(e)}\n{traceback.format_exc()}")

                    # 处理选项
                    options = question_data['options']
                    option_labels = options['labels']
                    option_texts = options['texts']
                    is_corrects = options['is_correct']
                    print(f"[{datetime.now()}] 开始处理选项，共 {len(option_labels)} 个选项")

                    # 处理选项图片
                    option_image_files = question_data['images']['option_image_extras'] or question_data['images']['option_images']
                    print(f"[{datetime.now()}] 待处理的选项图片数量: {len(option_image_files)}")
                    option_imgs_base64 = process_multiple_files(option_image_files)
                    for i, b64 in enumerate(option_imgs_base64):
                        if b64:
                            print(f"[{datetime.now()}] 选项图片 {i} 转换成功，长度: {len(b64)}")
                        else:
                            print(f"[{datetime.now()}] 选项图片 {i} 转换失败")

                    # 创建选项记录
                    for opt_idx in range(len(option_labels)):
                        print(f"[{datetime.now()}] 处理选项 {opt_idx}: {option_labels[opt_idx]}")
                        # 处理选项正确性
                        current_is_correct = False
                        if opt_idx < len(is_corrects) and is_corrects[opt_idx] is not None:
                            current_is_correct = str(is_corrects[opt_idx]).lower() in ['true', 'on', '1', 'yes']
                        print(f"[{datetime.now()}] 选项 {option_labels[opt_idx]} 正确性: {current_is_correct}")

                        # 匹配选项图片
                        opt_img_base64 = option_imgs_base64[opt_idx] if opt_idx < len(option_imgs_base64) else None
                        img_status = "有图片" if (opt_img_base64 and len(opt_img_base64) > 0) else "无图片"
                        print(f"[{datetime.now()}] 选项 {option_labels[opt_idx]}: {img_status}")

                        # 创建选项
                        option = QuestionOption(
                            question_id=question.question_id,
                            option_label=option_labels[opt_idx],
                            option_text=option_texts[opt_idx] if opt_idx < len(option_texts) else '',
                            is_correct=current_is_correct,
                            image_base64=opt_img_base64,
                            sort_order=opt_idx
                        )
                        db.session.add(option)
                        print(f"[{datetime.now()}] 选项 {option_labels[opt_idx]} 已添加到会话")

                # 提交事务
                print(f"\n[{datetime.now()}] 准备提交事务，新增题目ID: {added_question_ids}")
                db.session.commit()
                print(f"[{datetime.now()}] 事务提交成功")
                return {
                    'msg': '题目和选项（含图片）添加成功',
                    'question_ids': added_question_ids
                }, 201

            except Exception as e:
                db.session.rollback()
                error_msg = f"数据库操作错误: {str(e)}\n{traceback.format_exc()}"
                print(f"[{datetime.now()}] {error_msg}")
                return {'msg': f'服务器错误: {str(e)}'}, 500

        except Exception as e:
            error_msg = f"处理添加题目请求错误: {str(e)}\n{traceback.format_exc()}"
            print(f"[{datetime.now()}] {error_msg}")
            return {'msg': f'数据处理错误: {str(e)}'}, 400
