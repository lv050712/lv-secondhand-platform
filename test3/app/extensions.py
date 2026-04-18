from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask import jsonify

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = None

@login_manager.unauthorized_handler
def unauthorized():
    return jsonify({'code': 401, 'message': '请先登录'}), 401

@login_manager.user_loader
def load_user(user_id):
    from app.models.user import User
    return User.query.get(int(user_id))
