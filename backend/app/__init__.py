# backend/app/__init__.py

import os
import sys
from flask import Flask
from .config import Config
from .extensions import db, api, cors  # ✅ 从 extensions 导入 api 对象
from .apiVersion.v1.auth import ns as auth_ns  # 导入你的认证命名空间
from .apiVersion.v1.examIn import ns as exam_ns  # 导入考试命名空间
from flask_migrate import Migrate  # ✅ 在文件顶部导入 Migrate
from .utils import imgToBase64  # 导入你的工具模块

from .apiVersion.v1.examOut import ns as exam2_ns  # 导入新的考试命名空间
from .apiVersion.v1.testNS import upload_ns as upload_ns  # 导入测试命名空间


#正确扫描路径使所有包导入
# 获取当前文件（__init__.py）的绝对路径，然后向上回溯到项目根目录
# 假设结构为: your_project_root/app/__init__.py
current_dir = os.path.dirname(os.path.abspath(__file__))  # 获取 app 目录的路径
project_root = os.path.dirname(current_dir)  # 获取 app 的父目录，即项目根目录

# 将项目根目录添加到 sys.path 的开头，优先从此处查找模块
if project_root not in sys.path:
    sys.path.insert(0, project_root)


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # ✅ 初始化扩展
    db.init_app(app)
    cors.init_app(app, resources={
        r"/exam/*": {"origins": "*"},           # 允许所有来源访问 /exam 开头的路径
        r"/auth/api/*": {"origins": "http://localhost:3000"}  # 保留你原有的 auth 路由限制
    })
    api.init_app(app)  # ✅ 正确！api 是从 extensions.py 导入的，有 init_app() 方法

    migrate = Migrate(app, db)  # ✅ 这是关键！让 Flask-Migrate 绑定到 app 和 db

    # ✅ 注册你的 API 命名空间（比如登录路由）
    api.add_namespace(auth_ns)
    api.add_namespace(exam_ns)  # 注册考试命名空间
    api.add_namespace(exam2_ns)  # 注册新的考试命名空间
    api.add_namespace(upload_ns)  # 注册测试命名空间

    # 可选：创建数据库表（通常在首次运行时使用）
    # with app.app_context():
    #     db.create_all()

    return app