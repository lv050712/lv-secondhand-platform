import os
from flask import Flask
from .config import Config
from .extensions import db, login_manager

def create_app(config_class=Config):
    basedir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    static_dir = os.path.join(basedir, 'public')
    app = Flask(__name__, static_folder=static_dir, static_url_path='')
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)
    from flask_cors import CORS
    CORS(app, resources={r"/api/*": {"origins": "*"}}, supports_credentials=True)

    from .routes.auth import auth_bp
    from .routes.items import items_bp
    from .routes.user import user_bp
    from .routes.trade import trade_bp
    from .routes.trending import trending_bp
    from .routes.payment import payment_bp

    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(items_bp, url_prefix='/api/items')
    app.register_blueprint(user_bp, url_prefix='/api/user')
    app.register_blueprint(trade_bp, url_prefix='/api/trade')
    app.register_blueprint(trending_bp, url_prefix='/api/trending')
    app.register_blueprint(payment_bp, url_prefix='/api/payment')

    @app.route('/')
    def index():
        return app.send_static_file('index.html')

    @app.route('/login.html')
    def login_page():
        return app.send_static_file('login.html')

    @app.route('/register.html')
    def register_page():
        return app.send_static_file('register.html')

    @app.route('/chat.html')
    def chat_page():
        return app.send_static_file('chat.html')

    @app.route('/detail.html')
    def detail_page():
        return app.send_static_file('detail.html')

    @app.route('/profile.html')
    def profile_page():
        return app.send_static_file('profile.html')

    @app.route('/post.html')
    def post_page():
        return app.send_static_file('post.html')

    @app.route('/orders_sold.html')
    def orders_sold_page():
        return app.send_static_file('orders_sold.html')

    @app.route('/orders_bought.html')
    def orders_bought_page():
        return app.send_static_file('orders_bought.html')

    @app.route('/following.html')
    def following_page():
        return app.send_static_file('following.html')

    @app.route('/history.html')
    def history_page():
        return app.send_static_file('history.html')

    @app.route('/payment.html')
    def payment_page():
        return app.send_static_file('payment.html')

    @app.route('/user_profile.html')
    def user_profile_page():
        return app.send_static_file('user_profile.html')

    @app.route('/edit_profile.html')
    def edit_profile_page():
        return app.send_static_file('edit_profile.html')

    with app.app_context():
        from app.models.user import User
        from app.models.item import Item
        from app.models.interaction import Wishlist, Message, Order, Follow, BrowsingHistory
        db.create_all()

    return app
