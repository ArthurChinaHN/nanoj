import base64
import uuid
from flask import json, request
from flask_restx import Resource, Namespace, fields, reqparse
from werkzeug.datastructures import FileStorage
from ...models.exam import ExamPaper, Institution, ExamLevel, Language, ExamQuestion, QuestionImage, QuestionOption
from ...extensions import db
from ...utils.logger import api_logger
from ...utils.imgToBase64 import process_multiple_files_fixed

import re
import traceback
from datetime import datetime

ns = Namespace('examIn', description='试题录入相关操作')

ns.__schema__ = {
    'consumes': ['multipart/form-data'],
    'produces': ['application/json']
}


# 选项索引到标签的映射
OPTION_INDEX_MAP = {0: 'A', 1: 'B', 2: 'C', 3: 'D'}
VALID_OPTIONS = {'A', 'B', 'C', 'D'}
VALID_INDICES = {0, 1, 2, 3}

# 自定义解析带有索引的表单数据 - 完整支持A/B/C/D选项
def parse_indexed_form_data():
    """解析带有索引的表单数据，支持A/B/C/D四个选项的完整处理"""
    questions = {}
    
    try:
        api_logger.info("开始解析考试题目表单数据")
        api_logger.debug("收到的文件列表:")
        for file in request.files.values():
            api_logger.debug(f"字段名: {file.name}, 文件名: {file.filename}, 大小: {file.content_length}")
        
        print("\n=== 收到的表单字段 ===")
        form_data = request.form.to_dict(flat=False)
        for key, value in form_data.items():
            api_logger.debug(f"表单字段: {key} = {value}")

        data = {
            'institution_code': request.form.get('institution_code'),
            'level_number': int(request.form.get('level_number')) if request.form.get('level_number') else None,
            'language_code': request.form.get('language_code'),
            'exam_year': int(request.form.get('exam_year')) if request.form.get('exam_year') else None,
            'exam_month': int(request.form.get('exam_month')) if request.form.get('exam_month') else None,
            'questions': {}
        }
        api_logger.info(f"基础参数解析完成: 机构={data['institution_code']}, 级别={data['level_number']}")

        # 提取所有题目索引
        question_indices = set()
        question_pattern = re.compile(r'questions\[(\d+)\]\[.*\]')
        for key in request.form.keys():
            match = question_pattern.match(key)
            if match:
                idx = int(match.group(1))
                question_indices.add(idx)
                
        api_logger.info(f"发现 {len(question_indices)} 个题目索引: {sorted(question_indices)}")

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
                        
            api_logger.debug(f"解析题目 {question_idx} 完成，包含 {len(question_indices)} 个选项")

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
                
                api_logger.debug(f"解析选项 {label}: {options[opt_idx]}")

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
            api_logger.info(f"题目 {question_idx} 解析完成，包含 {len(options)} 个选项")

        # 解析图片文件 - 处理所有题干图片和选项图片
        for file_key in request.files:
            file = request.files[file_key]
            if not file or file.filename.strip() == '':
                continue
            
            api_logger.info(f"处理图片字段: {file_key}，文件名: {file.filename}")

            # 匹配题干图片（处理数组形式的多个图片）
            q_img_match = re.match(r'questions\[(\d+)\]\[question_images\]\[(\d+)\]', file_key)
            if q_img_match:
                idx = int(q_img_match.group(1))
                if idx in data['questions']:
                    data['questions'][idx]['images']['question_images'].append(file)
                    api_logger.info(f"题目 {idx} 添加题干图片: {file.filename}，当前累计: {len(data['questions'][idx]['images']['question_images'])}张")
                continue

            # 匹配选项图片（支持多个图片，使用序号索引）
            opt_img_match = re.match(r'questions\[(\d+)\]\[options\]\[(\d+)\]\[image_extra\]\[(\d+)\]', file_key)
            if opt_img_match:
                q_idx = int(opt_img_match.group(1))
                o_idx = int(opt_img_match.group(2))
                img_idx = int(opt_img_match.group(3))  # 图片序号
                
                if o_idx in VALID_INDICES and q_idx in data['questions'] and o_idx in data['questions'][q_idx]['options']:
                    label = OPTION_INDEX_MAP[o_idx]
                    if o_idx not in data['questions'][q_idx]['images']['option_images']:
                        data['questions'][q_idx]['images']['option_images'][o_idx] = []
                    # 确保按序号顺序添加
                    data['questions'][q_idx]['images']['option_images'][o_idx].insert(img_idx, file)
                    api_logger.info(f"题目 {q_idx} 选项 {label} 添加选项图片（序号{img_idx}）")
                else:
                    api_logger.warning(f"忽略无效选项图片: 题目{q_idx} 选项索引{o_idx}")
                continue

            api_logger.warning(f"无法识别的图片字段: {file_key}，已忽略该文件")
        api_logger.info("表单数据解析完成")
        return data
    except Exception as e:
        error_msg = f"解析数据错误: {str(e)}\n{traceback.format_exc()}"
        api_logger.error(error_msg)
        api_logger.critical("解析考试题目表单数据失败，无法继续处理请求")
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
    'image_base64': fields.String(description='选项图片Base64编码，多图用|||分隔')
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
    'question_image_base64': fields.String(description='题干图片Base64编码，多图用|||分隔'),
    'options': fields.List(fields.Nested(question_option_model), required=True, min_items=2, max_items=4)
})

@ns.route('/baseinfo/<int:exam_id>')
class ExamBaseInfo(Resource):
    @ns.marshal_with(exam_base_model)
    def get(self, exam_id):
        """查询考试基础信息"""
        try:
            api_logger.info(f"查询考试基础信息: exam_id={exam_id}")
            exam = ExamPaper.query.get(exam_id)
            if not exam:
                api_logger.warning(f"考试不存在: exam_id={exam_id}")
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
                api_logger.warning(f"试卷不存在: {params}")
                ns.abort(404, '试卷不存在')
            api_logger.info(f"查询试卷详情成功: paper_id={paper.paper_id}")
            questions = []
            for q in paper.questions:
                # 按A/B/C/D顺序排序选项
                options = sorted([
                    {
                        "option_id": o.option_id,
                        "option_label": o.option_label,
                        "option_text": o.option_text,
                        "is_correct": o.is_correct,
                        "image_base64": "存在" if o.image_base64 else "不存在",
                        "image_count": len(o.image_base64.split('|||')) if o.image_base64 else 0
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
                    "image_count": len(q.image_base64.split('|||')) if q.image_base64 else 0,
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
        """向指定试卷插入题目及其选项（支持多图片）"""
        try:
            api_logger.info("开始处理添加题目请求")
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
            api_logger.info(f"找到试卷: paper_id={paper.paper_id}")

            try:
                added_question_ids = []
                
                # 按题目索引升序处理
                for question_idx in sorted(data['questions'].keys()):
                    question_data = data['questions'][question_idx]
                    api_logger.info(f"处理题目 {question_idx}: {question_data}")
                    
                    # 获取下一个可用的题目序号
                    next_question_number = self._get_next_question_number(paper.paper_id)
                    
                    # 处理题干图片
                    image_base64 = self._process_question_images_safely(question_data)
                    api_logger.info(f"题目 {question_idx} 题干图片处理完成，base64长度: {len(image_base64)}")
                    
                    # 创建题目记录
                    question = ExamQuestion(
                        paper_id=paper.paper_id,
                        question_number=next_question_number,
                        question_type=question_data['question_type'],
                        content_text=question_data['content_text'],
                        content_html=question_data.get('content_html'),
                        image_md5=None,
                        score=question_data['score'],
                        difficulty=question_data['difficulty'],
                        standard_answer=question_data['standard_answer'],
                        answer_analysis=question_data.get('answer_analysis', ''),
                        knowledge_points=question_data.get('knowledge_points', ''),
                        image_base64=image_base64,
                        created_at=datetime.now(),
                    )
                    
                    db.session.add(question)
                    db.session.flush()
                    added_question_ids.append(question.question_id)
                    api_logger.info(f"题目 {question_idx} 创建成功: question_id={question.question_id}, question_number={next_question_number}")

                    # 处理选项
                    self._process_question_options(question.question_id, question_data)
                
                db.session.commit()
                return {
                    'msg': '题目和选项添加成功',
                    'question_ids': added_question_ids
                }, 201

            except Exception as e:
                db.session.rollback()
                api_logger.error(f"数据库操作错误: {str(e)}\n{traceback.format_exc()}")
                return {'msg': f'服务器错误: {str(e)}'}, 500

        except Exception as e:
            api_logger.error(f"处理请求错误: {str(e)}\n{traceback.format_exc()}")
            return {'msg': f'数据处理错误: {str(e)}'}, 400

    def _get_next_question_number(self, paper_id):
        """获取下一个可用的题目序号"""
        last_question = ExamQuestion.query.filter_by(paper_id=paper_id)\
            .order_by(ExamQuestion.question_number.desc()).first()
        
        if last_question:
            return last_question.question_number + 1
        return 1

    def _process_question_images_safely(self, question_data):
        """安全处理题干图片，将多张图片用三竖线分割存储为base64字符串"""
        question_images = question_data.get('images', {}).get('question_images', [])
        
        # 打印收到的图片数量
        api_logger.info(f"收到题干图片数量: {len(question_images)}张")
        
        # 如果没有图片，返回空字符串
        if not question_images:
            api_logger.info("题干没有图片，使用空字符串")
            return ""
        
        # 处理所有有效图片
        image_base64_list = []
        for i, image in enumerate(question_images, 1):
            # 验证图片对象有效性
            if not image or not hasattr(image, 'filename') or not image.filename:
                api_logger.warning(f"第{i}张图片无效，跳过")
                continue
                
            try:
                # 读取图片内容
                image.seek(0)
                image_data = image.read()
                
                if not image_data:
                    api_logger.warning(f"第{i}张图片内容为空，跳过")
                    continue
                    
                # 转换为base64
                base64_str = base64.b64encode(image_data).decode('utf-8')
                if base64_str and base64_str.strip():
                    image_base64_list.append(base64_str)
                    api_logger.info(f"成功处理第{i}张题干图片，文件名: {image.filename}")
                else:
                    api_logger.warning(f"第{i}张图片转换失败，跳过")
                    
            except Exception as e:
                api_logger.error(f"处理第{i}张图片时出错: {str(e)}，跳过该图片")
                continue
        
        # 用三竖线分割多个base64字符串
        combined_base64 = "|||" .join(image_base64_list)
        api_logger.info(f"题干图片处理完成，有效图片{len(image_base64_list)}/{len(question_images)}张")
        
        return combined_base64
    

    def _process_question_options(self, question_id, question_data):
        """处理题目选项"""
        options = question_data.get('options', {})
        
        if not options:
            api_logger.warning("题目没有选项数据，跳过该题目")
            return
            
        # 验证选项数量（2-4个）
        if not (2 <= len(options) <= 4):
            api_logger.warning(f"题目必须有2-4个选项，当前有{len(options)}个")
            return
        
        for opt_idx in sorted(options.keys()):
            if opt_idx not in VALID_INDICES:
                api_logger.warning(f"跳过无效选项索引: {opt_idx}")
                continue
                
            opt_data = options[opt_idx]
            label = OPTION_INDEX_MAP[opt_idx]
            api_logger.info(f"处理选项 {label}: {opt_data}")

            # 处理选项图片 - 参照题干图片处理方式，支持多图
            option_image_base64 = self._process_option_images_safely(question_data, opt_idx)
            
            # 创建选项记录
            option = QuestionOption(
                question_id=question_id,
                option_label=label,
                option_text=opt_data.get('text', ''),
                is_correct=bool(opt_data.get('is_correct', False)),
                image_base64=option_image_base64,  # 存储多图拼接的base64
                created_at=datetime.now(),
            )
            
            db.session.add(option)
            api_logger.info(f"选项 {label} 创建成功: question_id={question_id}")

    def _process_option_images_safely(self, question_data, opt_idx):
        """安全处理选项图片，支持多张图片并用三竖线拼接"""
        # 获取当前选项的所有图片
        option_images = question_data.get('images', {}).get('option_images', {}).get(opt_idx, [])
        label = OPTION_INDEX_MAP[opt_idx]
        
        # 打印收到的图片数量
        api_logger.info(f"收到选项 {label} 图片数量: {len(option_images)}张")
        
        # 如果没有图片，返回空字符串
        if not option_images:
            api_logger.info(f"选项 {label} 没有图片，使用空字符串")
            return ""
        
        # 处理所有有效图片
        image_base64_list = []
        for i, image in enumerate(option_images, 1):
            # 验证图片对象有效性
            if not image or not hasattr(image, 'filename') or not image.filename:
                api_logger.warning(f"选项 {label} 第{i}张图片无效，跳过")
                continue
                
            try:
                # 读取图片内容
                image.seek(0)
                image_data = image.read()
                
                if not image_data:
                    api_logger.warning(f"选项 {label} 第{i}张图片内容为空，跳过")
                    continue
                    
                # 转换为base64
                base64_str = base64.b64encode(image_data).decode('utf-8')
                if base64_str and base64_str.strip():
                    image_base64_list.append(base64_str)
                    api_logger.info(f"成功处理选项 {label} 第{i}张图片，文件名: {image.filename}")
                else:
                    api_logger.warning(f"选项 {label} 第{i}张图片转换失败，跳过")
                    
            except Exception as e:
                api_logger.error(f"处理选项 {label} 第{i}张图片时出错: {str(e)}，跳过该图片")
                continue
        
        # 用三竖线分割多个base64字符串
        combined_base64 = "|||" .join(image_base64_list)
        api_logger.info(f"选项 {label} 图片处理完成，有效图片{len(image_base64_list)}/{len(option_images)}张")
        
        return combined_base64
