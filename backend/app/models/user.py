# backend/app/models/user.py

from ..extensions import db

# 用户模型（注意：密码是明文存储，生产环境不推荐！）
class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)  # 明文存储，有安全风险！
    role = db.Column(db.String(50), nullable=False)  # 用户角色