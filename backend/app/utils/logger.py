import logging
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler

def setup_logging():
    """配置应用日志系统"""
    # 创建日志记录器
    logger = logging.getLogger('exam_api')
    logger.setLevel(logging.INFO)
    
    # 防止日志重复记录
    if logger.handlers:
        logger.handlers.clear()
    
    # 文件处理器 - 按大小轮转
    file_handler = RotatingFileHandler(
        'logs/exam_api.log', 
        maxBytes=1024 * 1024 * 10,  # 10MB
        backupCount=5,
        encoding='utf-8'
    )
    
    # 控制台处理器
    console_handler = logging.StreamHandler()
    
    # 格式化器
    formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)s in %(module)s: %(message)s'
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    # 添加处理器
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger

# 在适当的地方初始化日志（如应用创建后）
api_logger = setup_logging()