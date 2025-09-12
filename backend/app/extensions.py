# backend/app/extensions.py

from flask_sqlalchemy import SQLAlchemy
from flask_restx import Api
from flask_cors import CORS


# ✅ 这才是真正的 Flask-RESTX 的 Api 对象
db = SQLAlchemy()
api = Api(version='1.0', title='nanoj API', description='nanoj API文档')  # 有 init_app() 方法
cors = CORS()