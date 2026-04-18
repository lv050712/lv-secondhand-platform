import os
import time
import uuid
import hashlib
import base64
import io
import requests
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required, current_user
from app.models.item import Item
from app.models.interaction import Order
from app.extensions import db

payment_bp = Blueprint('payment', __name__)


def _generate_out_trade_no():
    return int(time.time() * 1000)


@payment_bp.route('/alipay/create', methods=['POST'])
@login_required
def alipay_create():
    data = request.get_json()
    item_id = data.get('item_id')
    if not item_id:
        return jsonify({'code': 400, 'message': '缺少item_id'}), 400

    item = Item.query.get(item_id)
    if not item:
        return jsonify({'code': 404, 'message': '商品不存在'}), 404

    if item.seller_id == current_user.id:
        return jsonify({'code': 400, 'message': '不能购买自己的商品'}), 400

    if item.status != '在售':
        return jsonify({'code': 400, 'message': '商品不可购买'}), 400

    existing_order = Order.query.filter_by(item_id=item.id, status='待确认').first()
    if existing_order:
        return jsonify({'code': 400, 'message': '商品已被他人预订'}), 400

    out_trade_no = str(_generate_out_trade_no())
    total_amount = str(float(item.sell_price))
    subject = item.title

    try:
        from app.alipay_config import alipay

        if not alipay.appid:
            return _mock_alipay_create(item, out_trade_no, total_amount, subject)

        order_string = alipay.api_alipay_trade_page_pay(
            out_trade_no=out_trade_no,
            total_amount=total_amount,
            subject=subject,
            return_url=os.getenv('ALIPAY_RETURN_URL', 'http://127.0.0.1:5000/payment.html?status=success'),
            notify_url=os.getenv('ALIPAY_NOTIFY_URL', None)
        )

        alipay_url = "https://openapi.alipaydev.com/gateway.do?" + order_string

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

        return jsonify({
            'code': 200,
            'message': '支付宝订单创建成功',
            'pay_url': alipay_url,
            'out_trade_no': out_trade_no,
            'order_id': order.id
        }), 200

    except Exception as e:
        return _mock_alipay_create(item, out_trade_no, total_amount, subject)


def _mock_alipay_create(item, out_trade_no, total_amount, subject):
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

    return jsonify({
        'code': 200,
        'message': '模拟支付订单创建成功',
        'pay_url': None,
        'out_trade_no': out_trade_no,
        'order_id': order.id,
        'mock': True
    }), 200


@payment_bp.route('/alipay/notify', methods=['POST'])
def alipay_notify():
    from app.alipay_config import alipay

    data = request.form.to_dict()
    signature = data.pop("sign", None)
    sign_type = data.pop("sign_type", None)

    success = alipay.verify(data, signature)
    if success and data.get('trade_status') in ('TRADE_SUCCESS', 'TRADE_FINISHED'):
        out_trade_no = data.get('out_trade_no')
        trade_no = data.get('trade_no')
        order = Order.query.filter_by(id=int(out_trade_no), status='待确认').first()
        if order:
            order.status = '已完成'
            order.completed_at = datetime.utcnow()
            item = Item.query.get(order.item_id)
            if item:
                item.status = '已售出'
            db.session.commit()

    return 'success'


@payment_bp.route('/alipay/return', methods=['GET'])
def alipay_return():
    from app.alipay_config import alipay

    data = request.args.to_dict()
    signature = data.pop("sign", None)
    sign_type = data.pop("sign_type", None)

    success = alipay.verify(data, signature)
    if success:
        return jsonify({'code': 200, 'message': '支付成功'})

    return jsonify({'code': 400, 'message': '验签失败'}), 400


@payment_bp.route('/wechat/create', methods=['POST'])
@login_required
def wechat_create():
    data = request.get_json()
    item_id = data.get('item_id')
    if not item_id:
        return jsonify({'code': 400, 'message': '缺少item_id'}), 400

    item = Item.query.get(item_id)
    if not item:
        return jsonify({'code': 404, 'message': '商品不存在'}), 404

    if item.seller_id == current_user.id:
        return jsonify({'code': 400, 'message': '不能购买自己的商品'}), 400

    if item.status != '在售':
        return jsonify({'code': 400, 'message': '商品不可购买'}), 400

    existing_order = Order.query.filter_by(item_id=item.id, status='待确认').first()
    if existing_order:
        return jsonify({'code': 400, 'message': '商品已被他人预订'}), 400

    from app.wechat_config import WECHAT_CONFIG

    if not WECHAT_CONFIG['appid'] or not WECHAT_CONFIG['mch_id']:
        return _mock_wechat_create(item)

    out_trade_no = str(_generate_out_trade_no())
    total_fee = int(float(item.sell_price) * 100)
    nonce_str = uuid.uuid4().hex

    params = {
        'appid': WECHAT_CONFIG['appid'],
        'mch_id': WECHAT_CONFIG['mch_id'],
        'nonce_str': nonce_str,
        'body': item.title,
        'out_trade_no': out_trade_no,
        'total_fee': str(total_fee),
        'spbill_create_ip': request.remote_addr,
        'notify_url': WECHAT_CONFIG['notify_url'],
        'trade_type': 'NATIVE',
        'product_id': str(item.id),
    }

    params['sign'] = _wechat_sign(params, WECHAT_CONFIG['api_key'])

    xml_data = _dict_to_xml(params)

    try:
        resp = requests.post(
            'https://api.mch.weixin.qq.com/pay/unifiedorder',
            data=xml_data.encode('utf-8'),
            headers={'Content-Type': 'application/xml'},
            timeout=10
        )
        result = _xml_to_dict(resp.content)

        if result.get('return_code') == 'SUCCESS' and result.get('result_code') == 'SUCCESS':
            code_url = result.get('code_url')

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

            qr_base64 = _generate_qr_base64(code_url)

            return jsonify({
                'code': 200,
                'message': '微信支付订单创建成功',
                'code_url': code_url,
                'qr_base64': qr_base64,
                'out_trade_no': out_trade_no,
                'order_id': order.id
            }), 200
        else:
            err_msg = result.get('return_msg', result.get('err_code_des', '未知错误'))
            return jsonify({'code': 500, 'message': f'微信支付下单失败: {err_msg}'}), 500

    except Exception as e:
        return _mock_wechat_create(item)


def _mock_wechat_create(item):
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

    mock_url = f"weixin://wxpay/bizpayurl?pr={uuid.uuid4().hex[:16]}"
    qr_base64 = _generate_qr_base64(mock_url)

    return jsonify({
        'code': 200,
        'message': '模拟微信支付订单创建成功',
        'code_url': mock_url,
        'qr_base64': qr_base64,
        'out_trade_no': str(_generate_out_trade_no()),
        'order_id': order.id,
        'mock': True
    }), 200


@payment_bp.route('/wechat/notify', methods=['POST'])
def wechat_notify():
    from app.wechat_config import WECHAT_CONFIG

    data = _xml_to_dict(request.data)
    if data.get('return_code') == 'SUCCESS':
        sign = data.pop('sign', None)
        calculated_sign = _wechat_sign(data, WECHAT_CONFIG['api_key'])
        if sign == calculated_sign and data.get('result_code') == 'SUCCESS':
            out_trade_no = data.get('out_trade_no')
            order = Order.query.filter_by(id=int(out_trade_no), status='待确认').first()
            if order:
                order.status = '已完成'
                order.completed_at = datetime.utcnow()
                item = Item.query.get(order.item_id)
                if item:
                    item.status = '已售出'
                db.session.commit()

    return '<xml><return_code><![CDATA[SUCCESS]]></return_code><return_msg><![CDATA[OK]]></return_msg></xml>'


@payment_bp.route('/wechat/query', methods=['POST'])
@login_required
def wechat_query():
    data = request.get_json()
    out_trade_no = data.get('out_trade_no')
    if not out_trade_no:
        return jsonify({'code': 400, 'message': '缺少out_trade_no'}), 400

    from app.wechat_config import WECHAT_CONFIG

    if not WECHAT_CONFIG['appid'] or not WECHAT_CONFIG['mch_id']:
        order = Order.query.filter_by(id=int(out_trade_no), buyer_id=current_user.id).first()
        if not order:
            return jsonify({'code': 404, 'message': '订单不存在'}), 404
        return jsonify({
            'code': 200,
            'trade_state': 'SUCCESS' if order.status == '已完成' else 'NOTPAY',
            'order': order.to_dict()
        }), 200

    nonce_str = uuid.uuid4().hex
    params = {
        'appid': WECHAT_CONFIG['appid'],
        'mch_id': WECHAT_CONFIG['mch_id'],
        'out_trade_no': out_trade_no,
        'nonce_str': nonce_str,
    }
    params['sign'] = _wechat_sign(params, WECHAT_CONFIG['api_key'])
    xml_data = _dict_to_xml(params)

    try:
        resp = requests.post(
            'https://api.mch.weixin.qq.com/pay/orderquery',
            data=xml_data.encode('utf-8'),
            headers={'Content-Type': 'application/xml'},
            timeout=10
        )
        result = _xml_to_dict(resp.content)

        if result.get('return_code') == 'SUCCESS' and result.get('result_code') == 'SUCCESS':
            trade_state = result.get('trade_state')
            if trade_state == 'SUCCESS':
                order = Order.query.filter_by(id=int(out_trade_no), status='待确认').first()
                if order:
                    order.status = '已完成'
                    order.completed_at = datetime.utcnow()
                    item = Item.query.get(order.item_id)
                    if item:
                        item.status = '已售出'
                    db.session.commit()

            return jsonify({
                'code': 200,
                'trade_state': trade_state,
                'order': order.to_dict() if order else None
            }), 200
        else:
            return jsonify({'code': 500, 'message': '查询失败'}), 500

    except Exception as e:
        return jsonify({'code': 500, 'message': str(e)}), 500


@payment_bp.route('/mock-pay', methods=['POST'])
@login_required
def mock_pay():
    data = request.get_json()
    order_id = data.get('order_id')
    if not order_id:
        return jsonify({'code': 400, 'message': '缺少order_id'}), 400

    order = Order.query.filter_by(id=order_id, buyer_id=current_user.id, status='待确认').first()
    if not order:
        return jsonify({'code': 404, 'message': '订单不存在或状态不正确'}), 404

    order.status = '已完成'
    order.completed_at = datetime.utcnow()
    item = Item.query.get(order.item_id)
    if item:
        item.status = '已售出'
    db.session.commit()

    return jsonify({
        'code': 200,
        'message': '模拟支付成功',
        'order': order.to_dict()
    }), 200


@payment_bp.route('/order/<int:order_id>', methods=['GET'])
@login_required
def get_payment_order(order_id):
    order = Order.query.filter_by(id=order_id).first()
    if not order:
        return jsonify({'code': 404, 'message': '订单不存在'}), 404
    if order.buyer_id != current_user.id and order.seller_id != current_user.id:
        return jsonify({'code': 403, 'message': '无权查看此订单'}), 403

    return jsonify({
        'code': 200,
        'order': order.to_dict()
    }), 200


def _wechat_sign(params, api_key):
    sorted_params = sorted(params.items(), key=lambda x: x[0])
    sign_str = '&'.join([f'{k}={v}' for k, v in sorted_params if v]) + f'&key={api_key}'
    return hashlib.md5(sign_str.encode('utf-8')).hexdigest().upper()


def _dict_to_xml(data):
    xml_parts = ['<xml>']
    for k, v in data.items():
        xml_parts.append(f'<{k}><![CDATA[{v}]]></{k}>')
    xml_parts.append('</xml>')
    return ''.join(xml_parts)


def _xml_to_dict(xml_content):
    import xml.etree.ElementTree as ET
    if isinstance(xml_content, bytes):
        xml_content = xml_content.decode('utf-8')
    root = ET.fromstring(xml_content)
    result = {}
    for child in root:
        result[child.tag] = child.text
    return result


def _generate_qr_base64(url):
    import qrcode
    qr = qrcode.QRCode(version=1, box_size=10, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)
    return base64.b64encode(buffer.getvalue()).decode('utf-8')
