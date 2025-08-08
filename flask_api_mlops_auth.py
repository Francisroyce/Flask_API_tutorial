from flask import Flask, request, jsonify, abort
from flask_sqlalchemy import SQLAlchemy
from flask_restful import Resource, Api, reqparse, fields, marshal_with
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from datetime import timedelta

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['JWT_SECRET_KEY'] = 'your_jwt_secret_key'
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=1)

db = SQLAlchemy(app)
api = Api(app)
jwt = JWTManager(app)

# User table definition
class UserModel(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)

    def __repr__(self):
        return f"User(name={self.name}, email={self.email})"

# Log table to simulate MLOps data tracking
class UserLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=False)
    action = db.Column(db.String(50), nullable=False)

user_args = reqparse.RequestParser()
user_args.add_argument('name', type=str, required=True, help='Name cannot be blank')
user_args.add_argument('email', type=str, required=True, help='Email cannot be blank')
user_args.add_argument('password', type=str, required=True, help='Password cannot be blank')

user_fields = {
    'id': fields.Integer,
    'name': fields.String,
    'email': fields.String
}

class Users(Resource):
    @jwt_required()
    @marshal_with(user_fields)
    def get(self):
        return UserModel.query.all()

    @marshal_with(user_fields)
    def post(self):
        args = user_args.parse_args()
        hashed_pw = generate_password_hash(args['password'])
        user = UserModel(name=args['name'], email=args['email'], password=hashed_pw)
        db.session.add(user)
        try:
            db.session.commit()
            log = UserLog(user_id=user.id, action="created")
            db.session.add(log)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return {"message": "User already exists."}, 400
        return user, 201

class User(Resource):
    @jwt_required()
    @marshal_with(user_fields)
    def get(self, id):
        user = UserModel.query.get(id)
        if not user:
            abort(404, "User not found")
        return user

    @jwt_required()
    @marshal_with(user_fields)
    def patch(self, id):
        args = user_args.parse_args()
        user = UserModel.query.get(id)
        if not user:
            abort(404, "User not found")
        user.name = args['name']
        user.email = args['email']
        user.password = generate_password_hash(args['password'])
        db.session.commit()
        log = UserLog(user_id=user.id, action="updated")
        db.session.add(log)
        db.session.commit()
        return user

    @jwt_required()
    def delete(self, id):
        user = UserModel.query.get(id)
        if not user:
            abort(404, "User not found")
        db.session.delete(user)
        db.session.commit()
        log = UserLog(user_id=id, action="deleted")
        db.session.add(log)
        db.session.commit()
        return '', 204

class Login(Resource):
    def post(self):
        parser = reqparse.RequestParser()
        parser.add_argument('email', type=str, required=True)
        parser.add_argument('password', type=str, required=True)
        args = parser.parse_args()

        user = UserModel.query.filter_by(email=args['email']).first()
        if user and check_password_hash(user.password, args['password']):
            access_token = create_access_token(identity=user.id)
            return {'access_token': access_token}, 200
        return {'message': 'Invalid credentials'}, 401

api.add_resource(Users, '/api/users/')
api.add_resource(User, '/api/users/<int:id>')
api.add_resource(Login, '/api/login')

@app.route('/')
def home():
    return '<h1>Flask REST API with JWT & MLOps Logging</h1>'

if __name__ == '__main__':
    print("Starting server with JWT and MLOps...")
    with app.app_context():
        db.create_all()
    app.run(debug=True)
