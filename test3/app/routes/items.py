from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from sqlalchemy import case, desc
from datetime import datetime
from app.models.item import Item
from app.models.user import User
from app.models.interaction import BrowsingHistory
from app.extensions import db

items_bp = Blueprint('items', __name__)

@items_bp.route('/', methods=['GET'])
def get_items():
    # 筛选参数
    course = request.args.get('course')
    spot = request.args.get('spot')
    keyword = request.args.get('keyword')
    category = request.args.get('category')
    sort_by_price = request.args.get('sort_by_price') # asc 或 desc
    
    query = Item.query.filter(Item.status == '在售')

    if course:
        query = query.filter(Item.course_name.ilike(f'%{course}%'))
    if spot:
        if spot == '面交':
            query = query.filter(Item.trade_spot.isnot(None), Item.trade_spot != '')
        else:
            query = query.filter(Item.trade_spot.ilike(f'%{spot}%'))
    if keyword:
        query = query.filter(Item.title.ilike(f'%{keyword}%'))
    if category:
        query = query.filter(Item.category == category)

    # 排序逻辑
    order_clauses = []
    
    # 同校区优先展示
    if current_user.is_authenticated and current_user.campus_name:
        order_clauses.append(
            case((User.campus_name == current_user.campus_name, 0), else_=1)
        )

    if sort_by_price == 'asc':
        order_clauses.append(Item.sell_price.asc())
    elif sort_by_price == 'desc':
        order_clauses.append(Item.sell_price.desc())
    
    # 默认按时间倒序
    order_clauses.append(Item.created_at.desc())

    # join users table to support campus_name sorting and retrieving seller info
    query = query.join(User, Item.seller_id == User.id)
    items = query.order_by(*order_clauses).all()

    result = []
    for item in items:
        data = item.to_dict()
        data['seller_campus'] = item.seller.campus_name
        result.append(data)

    return jsonify({'items': result}), 200

@items_bp.route('/', methods=['POST'])
@login_required
def create_item():
    data = request.get_json()
    
    title = data.get('title')
    sell_price = data.get('sell_price')
    condition = data.get('condition')
    
    if not all([title, sell_price, condition]):
        return jsonify({'error': 'Missing required fields'}), 400

    # 模拟图片上传，直接接受前端传来的伪URL列表或在这里生成
    images = data.get('images', [])
    if not images and data.get('upload_image_mock'):
        images = ["https://dummyimage.com/600x400/000/fff&text=" + title]

    item = Item(
        seller_id=current_user.id,
        title=title,
        description=data.get('description'),
        price=data.get('price'),
        sell_price=sell_price,
        category=data.get('category', '其他'),
        course_name=data.get('course_name'),
        major_tag=data.get('major_tag'),
        condition=condition,
        images=images,
        trade_spot=data.get('trade_spot')
    )
    
    db.session.add(item)
    db.session.commit()

    return jsonify({'message': 'Item published successfully', 'item': item.to_dict()}), 201

@items_bp.route('/<int:item_id>', methods=['GET'])
def get_item_detail(item_id):
    item = Item.query.get_or_404(item_id)

    item.views_count += 1

    if current_user.is_authenticated:
        bh = BrowsingHistory.query.filter_by(user_id=current_user.id, item_id=item_id).first()
        if bh:
            bh.viewed_at = datetime.utcnow()
        else:
            bh = BrowsingHistory(user_id=current_user.id, item_id=item_id)
            db.session.add(bh)

    db.session.commit()

    data = item.to_dict()
    data['seller_campus'] = item.seller.campus_name
    data['seller'] = item.seller.to_dict()
    return jsonify({'item': data}), 200

@items_bp.route('/<int:item_id>', methods=['PUT'])
@login_required
def update_item_status(item_id):
    item = Item.query.get_or_404(item_id)
    
    if item.seller_id != current_user.id:
        return jsonify({'code': 403, 'message': '无权操作'}), 403

    data = request.get_json()
    new_status = data.get('status')

    if new_status not in ['在售', '已预订', '已售出', '已下架']:
        return jsonify({'code': 400, 'message': '无效状态'}), 400

    item.status = new_status
    db.session.commit()

    return jsonify({'code': 200, 'message': '状态更新成功', 'item': item.to_dict()}), 200

@items_bp.route('/by-course/<course_name>', methods=['GET'])
def get_items_by_course(course_name):
    # 特色功能1：课程标签系统 - 按课程名搜索所有关联商品
    # 点击商品详情页的"适用课程"标签可跳转搜索同课程下的所有商品
    items = Item.query.filter(
        Item.course_name.ilike(f'%{course_name}%'),
        Item.status == '在售'
    ).order_by(Item.created_at.desc()).all()

    result = []
    for item in items:
        data = item.to_dict()
        data['seller_campus'] = item.seller.campus_name
        result.append(data)

    return jsonify({'items': result, 'course_name': course_name}), 200

@items_bp.route('/<int:item_id>', methods=['DELETE'])
@login_required
def delete_item(item_id):
    item = Item.query.get_or_404(item_id)

    if item.seller_id != current_user.id:
        return jsonify({'code': 403, 'message': '无权操作'}), 403

    db.session.delete(item)
    db.session.commit()

    return jsonify({'code': 200, 'message': '删除成功'}), 200