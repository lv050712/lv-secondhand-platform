import os
from alipay import AliPay

alipay = AliPay(
    appid=os.getenv('ALIPAY_APPID', ''),
    app_notify_url=os.getenv('ALIPAY_NOTIFY_URL', None),
    app_private_key_string=os.getenv('ALIPAY_PRIVATE_KEY', ''),
    alipay_public_key_string=os.getenv('ALIPAY_PUBLIC_KEY', ''),
    sign_type="RSA2",
    debug=os.getenv('ALIPAY_DEBUG', 'true').lower() == 'true'
)
