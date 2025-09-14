import base64
from werkzeug.datastructures import FileStorage

def file_storage_to_base64(file_storage):
    """将单个FileStorage对象转换为Base64字符串"""
    if not file_storage or not hasattr(file_storage, 'read'):
        return None
    
    try:
        # 检查是否有文件名（表示是有效文件）
        if not file_storage.filename:
            return None
            
        file_data = file_storage.read()
        if not file_data:
            return None
        
        base64_encoded = base64.b64encode(file_data).decode('utf-8')
        return base64_encoded
    except Exception as e:
        print(f"Error converting file to base64: {e}")
        return None

def process_multiple_files(file_list):
    """处理多个文件并返回base64字符串列表"""
    if not file_list or not isinstance(file_list, list):
        return []
    
    base64_list = []
    for file in file_list:
        if file and isinstance(file, FileStorage):
            base64_str = file_storage_to_base64(file)
            if base64_str:
                base64_list.append(base64_str)
    
    return base64_list