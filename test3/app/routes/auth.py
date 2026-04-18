from flask import Blueprint, request, jsonify, current_app
from flask_login import login_user, logout_user, login_required, current_user
from app.models.user import User
from app.extensions import db

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    try:
        data = request.get_json(silent=True)
        if not data:
            return jsonify({'code': 400, 'message': '请求数据格式错误，需为JSON'}), 400

        student_id = data.get('student_id', '').strip()
        username = data.get('username', '').strip()
        password = data.get('password', '')
        campus_name = data.get('campus_name', '').strip()

        if not student_id or not username or not password:
            return jsonify({'code': 400, 'message': '学号、昵称和密码为必填项'}), 400

        if len(password) < 6:
            return jsonify({'code': 400, 'message': '密码长度至少6位'}), 400

        # 校验邮箱后缀或学号规则
        domain = current_app.config.get('CAMPUS_EMAIL_DOMAIN', '@zmdvtc.edu.cn')
        if not (student_id.endswith(domain) or (student_id.isdigit() and len(student_id) >= 6)):
            return jsonify({'code': 400, 'message': f'必须使用校园邮箱({domain})或有效学号(纯数字≥6位)注册'}), 400

        if User.query.filter_by(student_id=student_id).first():
            return jsonify({'code': 409, 'message': '该学号/邮箱已注册，请直接登录'}), 409

        user = User(
            student_id=student_id,
            username=username,
            campus_name=campus_name if campus_name else None
        )
        user.set_password(password)

        db.session.add(user)
        db.session.commit()

        return jsonify({'code': 200, 'message': '注册成功', 'user': user.to_dict()}), 201

    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'注册异常: {e}')
        return jsonify({'code': 500, 'message': f'服务器错误: {str(e)}'}), 500


@auth_bp.route('/login', methods=['POST'])
def login():
    try:
        data = request.get_json(silent=True)
        if not data:
            return jsonify({'code': 400, 'message': '请求数据格式错误，需为JSON'}), 400

        login_id = data.get('login_id', '').strip()
        password = data.get('password', '')

        if not login_id or not password:
            return jsonify({'code': 400, 'message': '请输入学号和密码'}), 400

        user = User.query.filter((User.student_id == login_id) | (User.username == login_id)).first()

        if user is None or not user.check_password(password):
            return jsonify({'code': 401, 'message': '学号/邮箱或密码错误'}), 401

        login_user(user)
        return jsonify({'code': 200, 'message': '登录成功', 'user': user.to_dict()}), 200

    except Exception as e:
        current_app.logger.error(f'登录异常: {e}')
        return jsonify({'code': 500, 'message': f'服务器错误: {str(e)}'}), 500


@auth_bp.route('/logout', methods=['GET', 'POST'])
def logout():
    logout_user()
    return jsonify({'code': 200, 'message': '退出成功'}), 200
