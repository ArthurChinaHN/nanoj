import base64

def convert_image_to_base64(image_path):
    """
    将指定路径的图片文件转换为Base64编码的字符串。

    参数:
        image_path (str): 图片文件的路径。

    返回:
        str: Base64编码的字符串。
    """
    try:
        with open(image_path, 'rb') as image_file:
            encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
        return encoded_string
    except FileNotFoundError:
        raise FileNotFoundError(f"文件未找到: {image_path}")
    except Exception as e:
        raise Exception(f"转换过程中发生错误: {str(e)}")

# 可选：如果你接收的是文件对象（如通过 request.files），可以使用以下函数
def convert_image_file_to_base64(file_object):
    """
    将文件对象（如上传的文件）转换为Base64编码的字符串。

    参数:
        file_object (File): 文件对象，通常来自 request.files['file_key']。

    返回:
        str: Base64编码的字符串。
    """
    try:
        file_data = file_object.read()
        encoded_string = base64.b64encode(file_data).decode('utf-8')
        file_object.seek(0)  # 重置文件指针，以便后续可能再次读取
        return encoded_string
    except Exception as e:
        raise Exception(f"转换过程中发生错误: {str(e)}")