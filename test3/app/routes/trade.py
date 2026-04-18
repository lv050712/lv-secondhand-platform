from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from datetime import datetime
from app.models.item import Item
from app.models.user import User
from app.models.interaction import Message, Order
from app.extensions import db

trade_bp = Blueprint('trade', __name__)

@trade_bp.route('/reserve', methods=['POST'])
@login_required
def reserve_item():
    data = request.get_json()
    item_id = data.get('item_id')

    if not item_id:
        return jsonify({'code': 400, 'message': '缺少item_id'}), 400

    item = Item.query.get_or_404(item_id)

    if item.seller_id == current_user.id:
        return jsonify({'code': 400, 'message': '不能预订自己的商品'}), 400

    if item.status != '在售':
        return jsonify({'code': 400, 'message': '商品不可预订'}), 400

    existing_order = Order.query.filter_by(item_id=item.id, status='待确认').first()
    if existing_order:
        return jsonify({'code': 400, 'message': '商品已被他人预订'}), 400

    item.status = '已预订'

    order = Order(
        item_id=item.id,
        buyer_id=current_user.id,
        seller_id=item.seller_id,
        final_price=item.sell_price,
        status='待确认'
    )
    db.session.add(order)
    db.session.commit()

    return jsonify({'code': 200, 'message': '预订成功，等待卖家确认', 'order': order.to_dict(), 'item': item.to_dict()}), 200

@trade_bp.route('/complete', methods=['POST'])
@login_required
def complete_trade():
    data = request.get_json()
    item_id = data.get('item_id')

    if not item_id:
        return jsonify({'code': 400, 'message': '缺少item_id'}), 400

    item = Item.query.get_or_404(item_id)

    if item.seller_id != current_user.id:
        return jsonify({'code': 403, 'message': '仅卖家可确认完成'}), 403

    if item.status != '已预订':
        return jsonify({'code': 400, 'message': '商品未被预订'}), 400

    order = Order.query.filter_by(item_id=item.id, status='待确认').first()
    if not order:
        return jsonify({'code': 400, 'message': '未找到待确认订单'}), 400

    order.status = '已完成'
    order.completed_at = datetime.utcnow()
    item.status = '已售出'
    db.session.commit()

    return jsonify({'code': 200, 'message': '交易完成', 'order': order.to_dict()}), 200

@trade_bp.route('/cancel', methods=['POST'])
@login_required
def cancel_trade():
    data = request.get_json()
    item_id = data.get('item_id')

    if not item_id:
        return jsonify({'code': 400, 'message': '缺少item_id'}), 400

    item = Item.query.get_or_404(item_id)

    if item.status != '已预订':
        return jsonify({'code': 400, 'message': '商品未被预订'}), 400

    order = Order.query.filter_by(item_id=item.id, status='待确认').first()
    if order:
        order.status = '已取消'

    item.status = '在售'
    db.session.commit()

    return jsonify({'code': 200, 'message': '交易已取消'}), 200

@trade_bp.route('/message', methods=['POST'])
@login_required
def send_message():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'code': 400, 'message': '请求数据格式错误'}), 400

    receiver_id = data.get('receiver_id')
    content = data.get('content', '').strip()
    item_id = data.get('item_id')

    if not receiver_id or not content:
        return jsonify({'code': 400, 'message': '缺少接收者或内容'}), 400

    if int(receiver_id) == current_user.id:
        return jsonify({'code': 400, 'message': '不能给自己发消息'}), 400

    receiver = User.query.get(receiver_id)
    if not receiver:
        return jsonify({'code': 404, 'message': '接收者不存在'}), 404

    message = Message(
        item_id=item_id,
        sender_id=current_user.id,
        receiver_id=receiver_id,
        content=content
    )

    db.session.add(message)
    db.session.commit()

    return jsonify({'code': 200, 'message': '发送成功', 'data': message.to_dict()}), 201
