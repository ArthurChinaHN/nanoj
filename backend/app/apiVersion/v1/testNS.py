from flask_restx import Namespace, Resource, fields, reqparse
from werkzeug.datastructures import FileStorage
import base64
from io import BytesIO
import logging

# 创建命名空间
upload_ns = Namespace('upload', description='多文件上传接口')

# 配置日志
logger = logging.getLogger('file_upload')
logger.setLevel(logging.INFO)

upload_ns.__schema__ = {
    'consumes': ['multipart/form-data'],
    'produces': ['application/json']
}

# 增强版请求解析器
multi_upload_parser = reqparse.RequestParser()
multi_upload_parser.add_argument(
    'files',  # 字段名必须与前端一致
    type=FileStorage,
    location='files',
    required=True,
    action='append',
    help='至少上传一个文件(字段名必须为files)'
)

# 增强响应模型
upload_response = upload_ns.model('UploadResponse', {
    'success': fields.Boolean(required=True),
    'processed': fields.Integer(description='已处理文件数'),
    'valid': fields.Integer(description='有效文件数'),
    'errors': fields.List(fields.String),
    'results': fields.List(fields.String)
})

@upload_ns.route('/multiple')
class MultiFileUpload(Resource):
    @upload_ns.expect(multi_upload_parser)
    @upload_ns.marshal_with(upload_response)
    def post(self):
        """修复版多文件上传接口"""
        try:
            args = multi_upload_parser.parse_args()
            files = args.get('files', [])
            
            if not files:
                logger.error("未接收到任何文件")
                return {'success': False, 'errors': ['未上传任何文件']}, 400
                
            results = []
            errors = []
            
            for idx, file in enumerate(files):
                file_info = f"文件#{idx+1}[{getattr(file, 'filename', '无名文件')}]"
                try:
                    # 严格类型验证
                    if not isinstance(file, FileStorage):
                        errors.append(f"{file_info} 类型不合法")
                        continue
                        
                    # 验证文件可读性
                    if not hasattr(file, 'read'):
                        errors.append(f"{file_info} 不可读")
                        continue
                        
                    # 验证文件名
                    filename = getattr(file, 'filename', '')
                    if not filename or not filename.strip():
                        errors.append(f"{file_info} 文件名为空")
                        continue
                        
                    # 读取文件内容
                    file.seek(0)
                    content = file.read()
                    file.seek(0)
                    
                    if not content:
                        errors.append(f"{file_info} 内容为空")
                        continue
                        
                    # Base64编码
                    try:
                        encoded = base64.b64encode(content).decode('utf-8')
                        if not encoded.strip():
                            raise ValueError("编码结果为空")
                            
                        results.append(encoded)
                        logger.info(f"成功处理 {file_info}")
                        
                    except Exception as encode_error:
                        errors.append(f"{file_info} 编码失败: {str(encode_error)}")
                        continue
                        
                except Exception as e:
                    errors.append(f"{file_info} 处理异常: {str(e)}")
                    logger.error(f"处理异常 {file_info}", exc_info=True)
                    continue
                    
            return {
                'success': len(results) > 0,
                'processed': len(files),
                'valid': len(results),
                'errors': errors,
                'results': results
            }
            
        except Exception as e:
            logger.error(f"接口处理异常: {str(e)}", exc_info=True)
            return {'success': False, 'errors': ['服务器处理错误']}, 500