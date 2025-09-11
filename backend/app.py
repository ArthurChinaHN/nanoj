from flask import Flask, request, jsonify
from flask_restx import Api, Resource, fields, Namespace
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:123456@localhost/nanoj'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = True
app.config['SECRET_KEY'] = 'arthur'  # 生产环境中请使用更复杂、保密的密钥

# 定义api
api = Api(app, version='1.0', title='nanoj API', description='nanoj API文档')
CORS(app, resources={r"/auth/api/*": {"origins": "http://localhost:3000"}})  # 允许跨域请求
db = SQLAlchemy(app)

# 定义用户模型 (密码字段为明文存储，生产环境不推荐)
class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)  # 【注意】明文存储，风险高！
    role = db.Column(db.String(50), nullable=False)  # 用户角色字段

# 创建数据库表（首次运行时创建）
with app.app_context():
    db.create_all()

# 创建一个认证命名空间
ns = api.namespace('auth', description='认证操作')

# 定义登录请求的数据模型
login_model = api.model('users', {
    'username': fields.String(required=True, description='用户名'),
    'password': fields.String(required=True, description='密码')
})

@ns.route('/api/login')
class Login(Resource):
    @ns.doc('login')
    @ns.expect(login_model)  # 声明期望的输入数据模型[7,8](@ref)
    def post(self):
        """用户登录"""
        # 1. 接收请求数据
        data = request.get_json()
        # 此处的数据验证已由 @api.expect 和 login_model 部分处理[7,8](@ref)
        if not data:
            return {'code': 400, 'msg': '请求数据必须为JSON格式'}, 400

        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            return {'code': 400, 'msg': '用户名和密码不能为空'}, 400

        # 2. 验证用户凭证 (直接比较明文密码)
        user = User.query.filter_by(username=username).first()
        
        # 【注意】直接比较明文密码，风险极高！[2,5](@ref)
        if user and user.password == password:
            # 3. 返回结果和角色 (登录成功)
            return {
                'code': 200,
                'msg': '登录成功',
                'role': user.role  # 返回用户角色
            }, 200
        else:
            # 用户名或密码错误
            return {
                'code': 401,
                'msg': '用户名或密码错误'
            }, 401

if __name__ == '__main__':
    app.run(debug=True, port=5000)