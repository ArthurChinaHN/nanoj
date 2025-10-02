import base64
from io import BytesIO
from werkzeug.datastructures import FileStorage
import logging

# 配置日志
logger = logging.getLogger('image_processor')
logger.setLevel(logging.INFO)

def process_multiple_files_fixed(file_storage_list, join_separator="|||"):
    """
    修复版多文件处理函数
    
    问题修复点：
    1. 确保正确处理FileStorage对象列表
    2. 验证文件内容有效性
    3. 完善错误处理机制
    """
    # 输入验证增强
    if not isinstance(file_storage_list, list):
        logger.error("输入必须是列表类型")
        return ""
    
    base64_list = []
    for i, file_storage in enumerate(file_storage_list):
        try:
            # 严格类型检查
            if not isinstance(file_storage, FileStorage):
                logger.warning(f"跳过非FileStorage对象(索引:{i})")
                continue
                
            # 文件名验证增强
            if not getattr(file_storage, 'filename', '').strip():
                logger.warning(f"跳过空文件名文件(索引:{i})")
                continue
                
            # 文件指针处理增强
            if not hasattr(file_storage, 'seek'):
                logger.warning(f"文件对象不支持seek操作(索引:{i})")
                continue
                
            # 重置指针并读取
            file_storage.seek(0)
            file_data = file_storage.read()
            file_storage.seek(0)  # 重置指针以便后续使用
            
            # 内容验证增强
            if not file_data:
                logger.warning(f"文件内容为空(索引:{i})")
                continue
                
            # Base64编码处理
            try:
                encoded = base64.b64encode(file_data).decode('utf-8')
                if not encoded.strip():
                    logger.warning(f"Base64编码结果为空(索引:{i})")
                    continue
                    
                base64_list.append(encoded)
                logger.info(f"成功处理第{i+1}个文件，Base64长度: {len(encoded)}")
                
            except Exception as encode_error:
                logger.error(f"Base64编码失败(索引:{i}): {str(encode_error)}")
                continue
                
        except Exception as e:
            logger.error(f"处理第{i+1}个文件时发生错误: {str(e)}")
            continue
    
    # 结果组装验证
    if not base64_list:
        logger.error("所有文件处理失败")
        return ""
        
    result = join_separator.join(base64_list)
    logger.info(f"成功处理{len(base64_list)}个文件，总长度: {len(result)}")
    return result

# 测试用例
def test_process_multiple_files():
    """验证修复后的函数"""
    # 创建测试文件
    valid_file = FileStorage(
        stream=BytesIO(b"valid_image_data"),
        filename="test.jpg"
    )
    empty_file = FileStorage(
        stream=BytesIO(b""),
        filename="empty.jpg"
    )
    invalid_file = "not_a_filestorage"
    
    # 测试混合文件处理
    result = process_multiple_files_fixed([valid_file, empty_file, invalid_file])
    print("测试结果:", "|||" in result)  # 应返回True
    
    # 测试空列表
    assert process_multiple_files_fixed([]) == ""
    
    # 测试无效输入
    assert process_multiple_files_fixed("not_a_list") == ""

if __name__ == "__main__":
    test_process_multiple_files()
