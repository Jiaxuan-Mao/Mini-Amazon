from flask import Flask
from flask_login import LoginManager
from .config import Config
from .db import DB

login = LoginManager()
login.login_view = 'users.login'


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)

    # Init DB and login
    app.db = DB(app)
    login.init_app(app)

    # -------------------------
    # Register Blueprints
    # -------------------------
    from .index import bp as index_bp
    app.register_blueprint(index_bp)

    from .users import bp as users_bp
    app.register_blueprint(users_bp)

    from .products import bp as products_bp
    app.register_blueprint(products_bp)

    from .cart import bp as cart_bp
    app.register_blueprint(cart_bp)

    from .feedback import bp as feedback_bp
    app.register_blueprint(feedback_bp)

    from .sellers import bp as sellers_bp
    app.register_blueprint(sellers_bp)

    from .inventory import bp as inventory_bp
    app.register_blueprint(inventory_bp)

    from .orders import bp as orders_bp
    app.register_blueprint(orders_bp)

    # ⭐ 新增：Top 页面蓝图
    from .top import bp as top_bp
    app.register_blueprint(top_bp)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
