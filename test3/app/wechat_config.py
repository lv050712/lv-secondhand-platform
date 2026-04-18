import os

WECHAT_CONFIG = {
    'appid': os.getenv('WECHAT_APPID', ''),
    'mch_id': os.getenv('WECHAT_MCH_ID', ''),
    'api_key': os.getenv('WECHAT_API_KEY', ''),
    'notify_url': os.getenv('WECHAT_NOTIFY_URL', ''),
    'trade_type': 'NATIVE',
}
