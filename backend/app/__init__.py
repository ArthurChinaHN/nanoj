# backend/app/__init__.py

from flask import Flask
from .config import Config
from .extensions import db, api, cors  # ✅ 从 extensions 导入 api 对象
from .apiVersion.v1.auth import ns as auth_ns  # 导入你的认证命名空间
from .apiVersion.v1.exam import ns as exam_ns  # 导入考试命名空间

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # ✅ 初始化扩展
    db.init_app(app)
    cors.init_app(app, resources={r"/auth/api/*": {"origins": "http://localhost:3000"}})
    api.init_app(app)  # ✅ 正确！api 是从 extensions.py 导入的，有 init_app() 方法

    # ✅ 注册你的 API 命名空间（比如登录路由）
    api.add_namespace(auth_ns)
    api.add_namespace(exam_ns)  # 注册考试命名空间

    # 可选：创建数据库表（通常在首次运行时使用）
    # with app.app_context():
    #     db.create_all()

    return app