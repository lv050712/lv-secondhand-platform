from datetime import datetime
from app.extensions import db

class Item(db.Model):
    __tablename__ = 'items'

    id = db.Column(db.Integer, primary_key=True)
    seller_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Numeric(10, 2))
    sell_price = db.Column(db.Numeric(10, 2), nullable=False)
    category = db.Column(db.Enum('教材', '数码', '生活', '美妆', '服饰', '其他', name='category_enum'), nullable=False, default='其他')
    course_name = db.Column(db.String(100))
    major_tag = db.Column(db.String(100))
    condition = db.Column(db.Enum('全新', '99新', '9新', '8新', name='condition_enum'), nullable=False)
    images = db.Column(db.JSON)
    trade_spot = db.Column(db.String(100))
    status = db.Column(db.Enum('在售', '已预订', '已售出', '已下架', name='status_enum'), nullable=False, default='在售')
    views_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    wishlists = db.relationship('Wishlist', backref='item', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'seller_id': self.seller_id,
            'seller': self.seller.to_dict() if self.seller else None,
            'title': self.title,
            'description': self.description,
            'price': float(self.price) if self.price else None,
            'sell_price': float(self.sell_price),
            'category': self.category,
            'course_name': self.course_name,
            'major_tag': self.major_tag,
            'condition': self.condition,
            'images': self.images or [],
            'trade_spot': self.trade_spot,
            'status': self.status,
            'views_count': self.views_count,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }