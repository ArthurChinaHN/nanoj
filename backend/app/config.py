# backend/app/config.py

class Config:
    # 修改后的数据库配置（添加sql_mode参数）
    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:123456@localhost/nanoj?charset=utf8mb4&sql_mode=NO_ENGINE_SUBSTITUTION'
    SQLALCHEMY_TRACK_MODIFICATIONS = True
    SECRET_KEY = 'arthur'