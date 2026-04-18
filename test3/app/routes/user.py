from datetime import datetime, date
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from app.models.user import User
from app.models.item import Item
from app.models.interaction import Wishlist, Message, Order, Follow, BrowsingHistory
from app.extensions import db

user_bp = Blueprint('user', __name__)

@user_bp.route('/profile', methods=['GET'])
@login_required
def get_profile():
    user = User.query.get(current_user.id)
    published_items = Item.query.filter_by(seller_id=user.id).order_by(Item.created_at.desc()).all()
    wishlist_items = [w.item for w in user.wishlists]
    sold_orders = Order.query.filter_by(seller_id=user.id).order_by(Order.created_at.desc()).all()
    bought_orders = Order.query.filter_by(buyer_id=user.id).order_by(Order.created_at.desc()).all()

    follower_count = Follow.query.filter_by(followee_id=user.id).count()
    following_count = Follow.query.filter_by(follower_id=user.id).count()

    return jsonify({
        'user': user.to_dict(),
        'published_items': [item.to_dict() for item in published_items],
        'wishlist': [item.to_dict() for item in wishlist_items],
        'sold_orders': [o.to_dict() for o in sold_orders],
        'bought_orders': [o.to_dict() for o in bought_orders],
        'follower_count': follower_count,
        'following_count': following_count
    }), 200

@user_bp.route('/profile/<int:user_id>', methods=['GET'])
def get_user_profile(user_id):
    user = User.query.get(user_id)
    if not user:
        return jsonify({'code': 404, 'message': '用户不存在'}), 404

    published_items = Item.query.filter_by(seller_id=user.id, status='在售').order_by(Item.created_at.desc()).all()
    follower_count = Follow.query.filter_by(followee_id=user.id).count()
    following_count = Follow.query.filter_by(follower_id=user.id).count()

    is_following = False
    if current_user.is_authenticated and current_user.id != user.id:
        is_following = Follow.query.filter_by(follower_id=current_user.id, followee_id=user.id).first() is not None

    return jsonify({
        'code': 200,
        'user': user.to_dict(),
        'items': [item.to_dict() for item in published_items],
        'follower_count': follower_count,
        'following_count': following_count,
        'is_following': is_following,
        'is_self': current_user.is_authenticated and current_user.id == user.id
    }), 200

@user_bp.route('/profile', methods=['PUT'])
@login_required
def update_profile():
    data = request.get_json()
    user = User.query.get(current_user.id)
    if 'username' in data: user.username = data['username']
    if 'avatar_url' in data: user.avatar_url = data['avatar_url']
    if 'campus_name' in data: user.campus_name = data['campus_name']
    if 'bio' in data: user.bio = data['bio']
    if 'gender' in data: user.gender = data['gender']
    if 'birthday' in data and data['birthday']:
        try:
            user.birthday = date.fromisoformat(data['birthday'])
        except (ValueError, TypeError):
            pass
    elif 'birthday' in data and not data['birthday']:
        user.birthday = None
    if 'school' in data: user.school = data['school']
    db.session.commit()
    return jsonify({'code': 200, 'message': '更新成功', 'user': user.to_dict()}), 200

@user_bp.route('/avatar', methods=['POST'])
@login_required
def update_avatar():
    data = request.get_json(silent=True)
    if not data or 'avatar_url' not in data:
        return jsonify({'code': 400, 'message': '缺少avatar_url'}), 400
    current_user.avatar_url = data['avatar_url']
    db.session.commit()
    return jsonify({'code': 200, 'message': '头像更新成功', 'avatar_url': current_user.avatar_url}), 200

@user_bp.route('/info', methods=['GET'])
def get_current_user_info():
    if current_user.is_authenticated:
        return jsonify({'code': 200, 'user': current_user.to_dict()}), 200
    return jsonify({'code': 401, 'message': '未登录'}), 401

@user_bp.route('/wishlist', methods=['POST'])
@login_required
def add_to_wishlist():
    data = request.get_json()
    item_id = data.get('item_id')
    if not item_id:
        return jsonify({'code': 400, 'message': '缺少item_id'}), 400
    existing = Wishlist.query.filter_by(user_id=current_user.id, item_id=item_id).first()
    if existing:
        return jsonify({'code': 409, 'message': '已在心愿单中'}), 409
    w = Wishlist(user_id=current_user.id, item_id=item_id)
    db.session.add(w)
    db.session.commit()
    return jsonify({'code': 200, 'message': '已加入心愿单'}), 200

@user_bp.route('/wishlist/<int:item_id>', methods=['DELETE'])
@login_required
def remove_from_wishlist(item_id):
    w = Wishlist.query.filter_by(user_id=current_user.id, item_id=item_id).first()
    if not w:
        return jsonify({'code': 404, 'message': '心愿单中无此商品'}), 404
    db.session.delete(w)
    db.session.commit()
    return jsonify({'code': 200, 'message': '已移出心愿单'}), 200

@user_bp.route('/favorites', methods=['GET'])
@login_required
def get_favorites():
    items = [w.item for w in current_user.wishlists]
    return jsonify({'code': 200, 'items': [item.to_dict() for item in items]}), 200

@user_bp.route('/favorites', methods=['POST'])
@login_required
def add_favorite():
    data = request.get_json()
    item_id = data.get('item_id')
    if not item_id:
        return jsonify({'code': 400, 'message': '缺少item_id'}), 400
    existing = Wishlist.query.filter_by(user_id=current_user.id, item_id=item_id).first()
    if existing:
        return jsonify({'code': 409, 'message': '已收藏'}), 409
    w = Wishlist(user_id=current_user.id, item_id=item_id)
    db.session.add(w)
    db.session.commit()
    return jsonify({'code': 200, 'message': '收藏成功'}), 200

@user_bp.route('/favorites/<int:item_id>', methods=['DELETE'])
@login_required
def remove_favorite(item_id):
    w = Wishlist.query.filter_by(user_id=current_user.id, item_id=item_id).first()
    if not w:
        return jsonify({'code': 404, 'message': '未收藏此商品'}), 404
    db.session.delete(w)
    db.session.commit()
    return jsonify({'code': 200, 'message': '取消收藏成功'}), 200

@user_bp.route('/follow', methods=['POST'])
@login_required
def follow_user():
    data = request.get_json()
    followee_id = data.get('followee_id')
    if not followee_id:
        return jsonify({'code': 400, 'message': '缺少followee_id'}), 400
    if int(followee_id) == current_user.id:
        return jsonify({'code': 400, 'message': '不能关注自己'}), 400
    existing = Follow.query.filter_by(follower_id=current_user.id, followee_id=followee_id).first()
    if existing:
        return jsonify({'code': 409, 'message': '已关注'}), 409
    f = Follow(follower_id=current_user.id, followee_id=followee_id)
    db.session.add(f)
    db.session.commit()
    return jsonify({'code': 200, 'message': '关注成功'}), 200

@user_bp.route('/follow/<int:followee_id>', methods=['DELETE'])
@login_required
def unfollow_user(followee_id):
    f = Follow.query.filter_by(follower_id=current_user.id, followee_id=followee_id).first()
    if not f:
        return jsonify({'code': 404, 'message': '未关注该用户'}), 404
    db.session.delete(f)
    db.session.commit()
    return jsonify({'code': 200, 'message': '取消关注成功'}), 200

@user_bp.route('/following', methods=['GET'])
@login_required
def get_following():
    follows = Follow.query.filter_by(follower_id=current_user.id).order_by(Follow.created_at.desc()).all()
    result = []
    for f in follows:
        user = User.query.get(f.followee_id)
        if user:
            item_count = Item.query.filter_by(seller_id=user.id, status='在售').count()
            result.append({
                'user_id': user.id,
                'username': user.username,
                'avatar_url': user.avatar_url,
                'campus_name': user.campus_name,
                'on_sale_count': item_count,
                'followed_at': f.created_at.isoformat() if f.created_at else None
            })
    return jsonify({'code': 200, 'following': result}), 200

@user_bp.route('/is-following/<int:user_id>', methods=['GET'])
@login_required
def is_following(user_id):
    f = Follow.query.filter_by(follower_id=current_user.id, followee_id=user_id).first()
    return jsonify({'code': 200, 'is_following': f is not None}), 200

@user_bp.route('/history', methods=['GET'])
@login_required
def get_history():
    histories = BrowsingHistory.query.filter_by(user_id=current_user.id).order_by(BrowsingHistory.viewed_at.desc()).limit(50).all()
    return jsonify({'code': 200, 'history': [h.to_dict() for h in histories]}), 200

@user_bp.route('/history', methods=['DELETE'])
@login_required
def clear_history():
    BrowsingHistory.query.filter_by(user_id=current_user.id).delete()
    db.session.commit()
    return jsonify({'code': 200, 'message': '历史记录已清空'}), 200

@user_bp.route('/orders/sold', methods=['GET'])
@login_required
def get_sold_orders():
    orders = Order.query.filter_by(seller_id=current_user.id).order_by(Order.created_at.desc()).all()
    return jsonify({'code': 200, 'orders': [o.to_dict() for o in orders]}), 200

@user_bp.route('/orders/bought', methods=['GET'])
@login_required
def get_bought_orders():
    orders = Order.query.filter_by(buyer_id=current_user.id).order_by(Order.created_at.desc()).all()
    return jsonify({'code': 200, 'orders': [o.to_dict() for o in orders]}), 200

@user_bp.route('/messages/conversations', methods=['GET'])
@login_required
def get_conversations():
    sent = db.session.query(Message.receiver_id).filter(Message.sender_id == current_user.id)
    received = db.session.query(Message.sender_id).filter(Message.receiver_id == current_user.id)
    other_user_ids = sent.union(received).distinct()
    conversations = []
    for row in other_user_ids:
        other_id = row[0]
        user = User.query.get(other_id)
        if not user: continue
        last_msg = Message.query.filter(
            ((Message.sender_id == current_user.id) & (Message.receiver_id == other_id)) |
            ((Message.sender_id == other_id) & (Message.receiver_id == current_user.id))
        ).order_by(Message.created_at.desc()).first()
        unread_count = Message.query.filter_by(sender_id=other_id, receiver_id=current_user.id, is_read=False).count()
        conversations.append({
            'user_id': user.id, 'username': user.username, 'avatar_url': user.avatar_url,
            'last_message': last_msg.content if last_msg else '',
            'last_time': last_msg.created_at.isoformat() if last_msg else '',
            'unread_count': unread_count
        })
    conversations.sort(key=lambda x: x['last_time'], reverse=True)
    return jsonify({'code': 200, 'conversations': conversations}), 200

@user_bp.route('/messages/<int:user_id>', methods=['GET'])
@login_required
def get_messages(user_id):
    messages = Message.query.filter(
        ((Message.sender_id == current_user.id) & (Message.receiver_id == user_id)) |
        ((Message.sender_id == user_id) & (Message.receiver_id == current_user.id))
    ).order_by(Message.created_at.asc()).all()
    for m in messages:
        if m.receiver_id == current_user.id and not m.is_read: m.is_read = True
    db.session.commit()
    return jsonify({'code': 200, 'messages': [m.to_dict() for m in messages]}), 200

@user_bp.route('/messages/unread', methods=['GET'])
@login_required
def get_unread_count():
    count = Message.query.filter_by(receiver_id=current_user.id, is_read=False).count()
    return jsonify({'code': 200, 'unread_count': count}), 200
