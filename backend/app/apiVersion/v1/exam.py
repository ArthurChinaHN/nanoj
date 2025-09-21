from flask import request
from flask_restx import Resource, Namespace, fields, reqparse
from werkzeug.datastructures import FileStorage
from ...models.exam import ExamPaper, Institution, ExamLevel, Language, ExamQuestion, QuestionImage, QuestionOption
from ...extensions import db
import re
import traceback
from datetime import datetime


ns = Namespace('exam', description='考试相关操作')

# 选项索引到标签的映射
OPTION_INDEX_MAP = {0: 'A', 1: 'B', 2: 'C', 3: 'D'}
VALID_OPTIONS = {'A', 'B', 'C', 'D'}
VALID_INDICES = {0, 1, 2, 3}

# 自定义解析带有索引的表单数据 - 完整支持A/B/C/D选项
def parse_indexed_form_data():
    """解析带有索引的表单数据，支持A/B/C/D四个选项的完整处理"""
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
            'questions': {}
        }
        print(f"\n[{datetime.now()}] 基础参数解析结果: {data}")

        # 提取所有题目索引
        question_indices = set()
        question_pattern = re.compile(r'questions\[(\d+)\]\[.*\]')
        for key in request.form.keys():
            match = question_pattern.match(key)
            if match:
                idx = int(match.group(1))
                question_indices.add(idx)
                print(f"发现题目索引: {idx}")
        
        # 解析带索引的题目 - 完整支持A/B/C/D选项
        for question_idx in question_indices:
            # 提取当前题目的有效选项索引（0-3）
            option_indices = set()
            option_pattern = re.compile(rf'questions\[{question_idx}\]\[options\]\[(\d+)\]\[.*\]')
            for key in request.form.keys():
                opt_match = option_pattern.match(key)
                if opt_match:
                    opt_idx = int(opt_match.group(1))
                    if opt_idx in VALID_INDICES:
                        option_indices.add(opt_idx)
                        print(f"发现有效选项索引: 题目{question_idx} 选项{opt_idx}({OPTION_INDEX_MAP[opt_idx]})")
            
            # 收集选项数据（A/B/C/D选项）
            options = {}
            for opt_idx in sorted(option_indices):
                label = OPTION_INDEX_MAP[opt_idx]
                
                options[opt_idx] = {
                    'label': label,
                    'text': request.form.get(f'questions[{question_idx}][options][{opt_idx}][text]'),
                    'is_correct': request.form.get(f'questions[{question_idx}][options][{opt_idx}][is_correct]'),
                    'image_extras': []
                }
                print(f"解析选项 {label}: {options[opt_idx]}")

            # 构建题目数据
            question_data = {
                'question_number': int(request.form.get(f'questions[{question_idx}][question_number]')) 
                                  if request.form.get(f'questions[{question_idx}][question_number]') else None,
                'question_type': request.form.get(f'questions[{question_idx}][question_type]'),
                'content_text': request.form.get(f'questions[{question_idx}][content_text]'),
                'content_html': request.form.get(f'questions[{question_idx}][content_html]'),
                'score': float(request.form.get(f'questions[{question_idx}][score]')) 
                         if request.form.get(f'questions[{question_idx}][score]') else None,
                'difficulty': int(request.form.get(f'questions[{question_idx}][difficulty]')) 
                              if request.form.get(f'questions[{question_idx}][difficulty]') else None,
                'standard_answer': request.form.get(f'questions[{question_idx}][standard_answer]'),
                'answer_analysis': request.form.get(f'questions[{question_idx}][answer_analysis]'),
                'knowledge_points': request.form.get(f'questions[{question_idx}][knowledge_points]'),
                'options': options,
                'images': {
                    'question_images': [],
                    'option_images': {}  # 结构: {选项索引: [图片文件列表]}
                }
            }
            data['questions'][question_idx] = question_data
            print(f"\n解析题目 {question_idx} 完成，包含 {len(options)} 个选项")

        # 解析图片文件 - 处理所有选项图片
        for file in request.files.values():
            if not file or file.filename.strip() == '':
                continue
            file_name = file.name
            print(f"\n处理图片: {file_name}")

            # 匹配题干图片
            q_img_match = re.match(r'questions\[(\d+)\]\[question_image\]\[\]', file_name)
            if q_img_match:
                idx = int(q_img_match.group(1))
                if idx in data['questions']:
                    data['questions'][idx]['images']['question_images'].append(file)
                    print(f"✅ 题干图片: 题目{idx}")
                continue

            # 匹配选项图片（支持所有选项）
            opt_img_match = re.match(r'questions\[(\d+)\]\[options\]\[(\d+)\]\[image\]', file_name)
            if opt_img_match:
                q_idx = int(opt_img_match.group(1))
                o_idx = int(opt_img_match.group(2))
                
                if o_idx in VALID_INDICES and q_idx in data['questions'] and o_idx in data['questions'][q_idx]['options']:
                    label = OPTION_INDEX_MAP[o_idx]
                    if o_idx not in data['questions'][q_idx]['images']['option_images']:
                        data['questions'][q_idx]['images']['option_images'][o_idx] = []
                    data['questions'][q_idx]['images']['option_images'][o_idx].append(file)
                    print(f"✅ 选项图片: 题目{q_idx} 选项{label}")
                else:
                    print(f"❌ 忽略无效选项图片: 题目{q_idx} 选项索引{o_idx}")
                continue

            # 匹配选项附加图片
            opt_extra_img_match = re.match(r'questions\[(\d+)\]\[options\]\[(\d+)\]\[image_extra\]\[\]', file_name)
            if opt_extra_img_match:
                q_idx = int(opt_extra_img_match.group(1))
                o_idx = int(opt_extra_img_match.group(2))
                
                if o_idx in VALID_INDICES and q_idx in data['questions'] and o_idx in data['questions'][q_idx]['options']:
                    label = OPTION_INDEX_MAP[o_idx]
                    if o_idx not in data['questions'][q_idx]['images']['option_images']:
                        data['questions'][q_idx]['images']['option_images'][o_idx] = []
                    data['questions'][q_idx]['images']['option_images'][o_idx].append(file)
                    print(f"✅ 选项附加图片: 题目{q_idx} 选项{label}")
                else:
                    print(f"❌ 忽略无效选项附加图片: 题目{q_idx} 选项索引{o_idx}")
                continue

            print(f"❌ 未匹配的图片字段: {file_name}")

        print(f"\n数据解析完成: {data}")
        return data
    except Exception as e:
        error_msg = f"解析数据错误: {str(e)}\n{traceback.format_exc()}"
        print(f"\n{error_msg}")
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
    'option_label': fields.String(required=True, description='选项标签（A/B/C/D）'),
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
    'standard_answer': fields.String(description='标准答案（A/B/C/D或组合）'),
    'answer_analysis': fields.String,
    'knowledge_points': fields.String,
    'question_image_base64': fields.String(description='题干图片Base64编码'),
    'options': fields.List(fields.Nested(question_option_model), required=True, min_items=2, max_items=4)
})

@ns.route('/baseinfo/<int:exam_id>')
class ExamBaseInfo(Resource):
    @ns.marshal_with(exam_base_model)
    def get(self, exam_id):
        """查询考试基础信息"""
        try:
            print(f"\n查询考试基础信息: exam_id={exam_id}")
            exam = ExamPaper.query.get(exam_id)
            if not exam:
                print(f"考试不存在: exam_id={exam_id}")
                ns.abort(404, '考试不存在')
            return exam
        except Exception as e:
            error_msg = f"查询考试信息错误: {str(e)}\n{traceback.format_exc()}"
            print(error_msg)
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
            print(f"\n查询试卷详情: {params}")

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
                print(f"试卷不存在: {params}")
                ns.abort(404, '试卷不存在')

            print(f"找到试卷: paper_id={paper.paper_id}")
            questions = []
            for q in paper.questions:
                # 按A/B/C/D顺序排序选项
                options = sorted([
                    {
                        "option_id": o.option_id,
                        "option_label": o.option_label,
                        "option_text": o.option_text,
                        "is_correct": o.is_correct,
                        "image_base64": "存在" if o.image_base64 else "不存在"
                    }
                    for o in q.options if o.option_label in VALID_OPTIONS
                ], key=lambda x: list(VALID_OPTIONS).index(x['option_label']))
                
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
        except Exception as e:
            error_msg = f"查询试卷详情错误: {str(e)}\n{traceback.format_exc()}"
            print(error_msg)
            ns.abort(500, error_msg)

@ns.route('/add_question_with_options')
class AddQuestionWithOptions(Resource):
    def post(self):
        """向指定试卷插入题目及其选项（完整支持A/B/C/D选项）"""
        from app.utils.imgToBase64 import file_storage_to_base64
        
        try:
            print(f"\n开始处理添加题目请求")
            data = parse_indexed_form_data()
            
            # 基础参数校验
            required_fields = ['institution_code', 'level_number', 'language_code', 'exam_year', 'exam_month']
            for field in required_fields:
                if not data.get(field):
                    error_msg = f"{field} 不能为空"
                    return {'msg': error_msg}, 400
            if not data.get('questions'):
                return {'msg': '至少需要一个题目'}, 400

            # 数据库查询
            institution = Institution.query.filter_by(institution_code=data['institution_code']).first()
            level = ExamLevel.query.filter_by(level_number=data['level_number']).first() 
            language = Language.query.filter_by(language_code=data['language_code']).first()
            
            if not institution:
                return {'msg': f'机构 {data["institution_code"]} 不存在'}, 404
            if not level:
                return {'msg': f'级别 {data["level_number"]} 不存在'}, 404
            if not language:
                return {'msg': f'语言 {data["language_code"]} 不存在'}, 404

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
                return {'msg': '试卷不存在'}, 404
            print(f"找到试卷: paper_id={paper.paper_id}")

            try:
                added_question_ids = []
                # 按题目索引升序处理
                for question_idx in sorted(data['questions'].keys()):
                    question_data = data['questions'][question_idx]
                    print(f"\n处理题目 {question_idx}")
                    
                    # 验证选项数量（2-4个）
                    if not (2 <= len(question_data['options']) <= 4):
                        return {'msg': f"题目{question_idx}必须包含2-4个选项（A/B/C/D）"}, 400
                    
                    # 创建题目记录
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
                    db.session.flush()  # 获取question_id
                    added_question_ids.append(question.question_id)
                    print(f"创建题目成功: question_id={question.question_id}")

                    # 处理题干图片
                    for img_idx, img_file in enumerate(question_data['images']['question_images'], 1):
                        if img_file and img_file.filename != '':
                            try:
                                image_base64 = file_storage_to_base64(img_file)
                                if image_base64:
                                    question_image = QuestionImage(
                                        question_id=question.question_id,
                                        image_base64=image_base64,
                                        image_order=img_idx
                                    )
                                    db.session.add(question_image)
                            except Exception as e:
                                print(f"处理题干图片错误: {str(e)}")

                    # 处理所有选项（A/B/C/D）
                    options = question_data['options']
                    for opt_idx in sorted(options.keys()):
                        if opt_idx not in VALID_INDICES:
                            continue
                            
                        opt_data = options[opt_idx]
                        label = OPTION_INDEX_MAP[opt_idx]
                        print(f"处理选项 {label}")

                        # 处理选项正确性
                        current_is_correct = False
                        if opt_data['is_correct'] is not None:
                            current_is_correct = str(opt_data['is_correct']).lower() in ['true', 'on', '1', 'yes']

                        # 处理选项图片
                        opt_img_base64 = None
                        if opt_idx in question_data['images']['option_images']:
                            opt_images = question_data['images']['option_images'][opt_idx]
                            if opt_images and len(opt_images) > 0:
                                try:
                                    opt_img_base64 = file_storage_to_base64(opt_images[0])
                                except Exception as e:
                                    print(f"处理选项{label}图片错误: {str(e)}")

                        # 创建选项记录
                        option = QuestionOption(
                            question_id=question.question_id,
                            option_label=label,
                            option_text=opt_data['text'] or '',
                            is_correct=current_is_correct,
                            image_base64=opt_img_base64,
                            sort_order=opt_idx  # 按A(0)→B(1)→C(2)→D(3)排序
                        )
                        db.session.add(option)
                        db.session.flush()

                        # 处理选项附加图片
                        if opt_idx in question_data['images']['option_images'] and len(question_data['images']['option_images'][opt_idx]) > 1:
                            for extra_img_idx, img_file in enumerate(question_data['images']['option_images'][opt_idx][1:], 2):
                                try:
                                    image_base64 = file_storage_to_base64(img_file)
                                    if image_base64:
                                        question_image = QuestionImage(
                                            question_id=question.question_id,
                                            option_id=option.option_id,
                                            image_base64=image_base64,
                                            image_order=extra_img_idx
                                        )
                                        db.session.add(question_image)
                                except Exception as e:
                                    print(f"处理选项{label}附加图片错误: {str(e)}")

                # 提交事务
                db.session.commit()
                return {
                    'msg': '题目和选项（含图片）添加成功',
                    'question_ids': added_question_ids
                }, 201

            except Exception as e:
                db.session.rollback()
                print(f"数据库操作错误: {str(e)}\n{traceback.format_exc()}")
                return {'msg': f'服务器错误: {str(e)}'}, 500

        except Exception as e:
            print(f"处理请求错误: {str(e)}\n{traceback.format_exc()}")
            return {'msg': f'数据处理错误: {str(e)}'}, 400
    