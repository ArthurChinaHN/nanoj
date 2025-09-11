# backend/app/api/v1/auth.py

from flask import request, jsonify
from flask_restx import Resource, Namespace, fields
from ...models.user import User
from ...extensions import api

# 创建认证命名空间
ns = Namespace('auth', description='认证操作')

# 定义登录请求的数据模型
login_model = ns.model('LoginModel', {
    'username': fields.String(required=True, description='用户名'),
    'password': fields.String(required=True, description='密码')
})

@ns.route('/api/login')
class Login(Resource):
    @ns.doc('login')
    @ns.expect(login_model)
    def post(self):
        """用户登录"""
        data = request.get_json()
        if not data:
            return {'code': 400, 'msg': '请求数据必须为JSON格式'}, 400

        username = data.get('username')
        password = data.get('password')

        if not username or not password:
            return {'code': 400, 'msg': '用户名和密码不能为空'}, 400

        user = User.query.filter_by(username=username).first()
        if user and user.password == password:
            return {
                'code': 200,
                'msg': '登录成功',
                'role': user.role
            }, 200
        else:
            return {
                'code': 401,
                'msg': '用户名或密码错误'
            }, 401