from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(50), unique=True, nullable=False)
    username = db.Column(db.String(50), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    real_name = db.Column(db.String(50))
    avatar_url = db.Column(db.String(255), default='img/avatar1.svg')
    campus_name = db.Column(db.String(50))
    bio = db.Column(db.Text, default='')
    gender = db.Column(db.Enum('male', 'female', 'secret', name='gender_enum'), default='secret')
    birthday = db.Column(db.Date, nullable=True)
    school = db.Column(db.String(100), default='驻马店职业技术学院')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    items = db.relationship('Item', backref='seller', lazy=True, cascade='all, delete-orphan')
    wishlists = db.relationship('Wishlist', backref='user', lazy=True, cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        gender_map = {'male': '男', 'female': '女', 'secret': '保密'}
        return {
            'id': self.id,
            'student_id': self.student_id,
            'username': self.username,
            'avatar_url': self.avatar_url,
            'campus_name': self.campus_name,
            'bio': self.bio or '',
            'gender': self.gender or 'secret',
            'gender_label': gender_map.get(self.gender, '保密'),
            'birthday': self.birthday.isoformat() if self.birthday else None,
            'school': self.school or '驻马店职业技术学院',
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
