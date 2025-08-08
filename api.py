print("Running Flask app...")

from flask import Flask, abort
from flask_sqlalchemy import SQLAlchemy
from flask_restful import Resource, Api, reqparse, fields, marshal_with
from sqlalchemy.exc import IntegrityError

# Initialize Flask app and configure SQLite database
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'

# Initialize SQLAlchemy and Flask-RESTful
db = SQLAlchemy(app)
api = Api(app)

# Define the User model with unique constraints on name and email
class UserModel(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(80), unique=True, nullable=False)

    def __repr__(self):
        return f"User(name={self.name}, email={self.email})"

# Define and validate expected arguments for POST requests
user_args = reqparse.RequestParser()
user_args.add_argument('name', type=str, required=True, help='Name cannot be blank')
user_args.add_argument('email', type=str, required=True, help='Email cannot be blank')

# Define the output structure for marshalling UserModel instances
user_fields = {
    'id': fields.Integer,
    'name': fields.String,
    'email': fields.String
}

# Resource for managing the collection of users
class Users(Resource):
    @marshal_with(user_fields)
    def get(self):
        # Retrieve and return all users
        return UserModel.query.all()
    
    @marshal_with(user_fields)
    def post(self):
        # Parse and validate incoming user data
        args = user_args.parse_args()
        user = UserModel(name=args['name'], email=args['email'])
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return {"message": "User with this name or email already exists."}, 400
        return user, 201

# Resource for handling operations on a single user
class User(Resource):
    @marshal_with(user_fields)
    def get(self, id):
        user = UserModel.query.filter_by(id=id).first()
        if not user:
            abort(404, "User not found")
        return user

    @marshal_with(user_fields)
    def patch(self, id):
        args = user_args.parse_args()
        user = UserModel.query.filter_by(id=id).first()
        if not user:
            abort(404, "User not found")
        user.name = args["name"]
        user.email = args["email"]
        db.session.commit()
        return user

    @marshal_with(user_fields)
    def delete(self, id):
        user = UserModel.query.filter_by(id=id).first()
        if not user:
            abort(404, "User not found")
        db.session.delete(user)
        db.session.commit()
        return '', 204  # Don't return user list here

# Register RESTful resources with appropriate endpoints
api.add_resource(Users, '/api/users/')
api.add_resource(User, '/api/users/<int:id>')

# Define a simple root endpoint
@app.route('/')
def home():
    return '<h1>Flask REST API</h1>'

# Entry point of the application
if __name__ == '__main__':
    print("Starting server...")
    with app.app_context():
        # Create database tables if they do not exist
        db.create_all()
    app.run(debug=True)
