# backend/app/config.py

class Config:
    # 数据库配置（请根据你的实际配置修改）
    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:123456@localhost/nanoj'
    SQLALCHEMY_TRACK_MODIFICATIONS = True
    SECRET_KEY = 'arthur'  # 生产环境请使用更安全的密钥！