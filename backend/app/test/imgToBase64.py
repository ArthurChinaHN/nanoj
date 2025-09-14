import base64

def image_to_base64(image_path):
    """
    将指定路径的图片文件转换为Base64编码字符串
    
    参数:
    image_path (str): 图片文件的路径
    
    返回:
    str: Base64编码的字符串
    """
    try:
        with open(image_path, "rb") as image_file:
            # 读取图片文件内容并进行Base64编码
            encoded_bytes = base64.b64encode(image_file.read())
            # 将字节对象解码为UTF-8字符串
            encoded_string = encoded_bytes.decode('utf-8')
            return encoded_string
    except IOError:
        print(f"错误：无法读取文件 '{image_path}'。请检查文件路径和权限。")
        return None
    except Exception as e:
        print(f"处理过程中发生意外错误: {e}")
        return None

# 使用示例
if __name__ == "__main__":
    # 替换为你的实际图片路径
    image_path = "C:/Users/lagen/Desktop/31.png"  
    
    base64_str = image_to_base64(image_path)
    
    if base64_str is not None:
        print("图片的Base64编码为:")
        print(base64_str)