from flask import Flask
from flask_login import LoginManager
from .config import Config
from .db import DB

# ---- Login manager ----
login = LoginManager()
login.login_view = 'users.login'   # 对应 users 蓝图里的 login 视图函数名


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)

    # ---- DB / Login 初始化 ----
    app.db = DB(app)
    login.init_app(app)

    # ---- 蓝图注册顺序（主页 -> 用户 -> 产品 -> 购物车 -> 反馈）----

    # 主页 / Index
    from .index import bp as index_bp
    app.register_blueprint(index_bp)

    # 用户
    from .users import bp as users_bp
    app.register_blueprint(users_bp)

    # 产品
    from .products import bp as products_bp
    app.register_blueprint(products_bp)

    # 购物车
    from .cart import bp as cart_bp
    app.register_blueprint(cart_bp)

    # 反馈
    from .feedback import bp as feedback_bp
    app.register_blueprint(feedback_bp)

    # Seller fulfillment
    from .sellers import bp as sellers_bp
    app.register_blueprint(sellers_bp)

    # Inventory（Seller）
    from .inventory import bp as inventory_bp
    app.register_blueprint(inventory_bp)

    # ⭐️ Buyer Orders（新增）
    from .orders import bp as orders_bp
    app.register_blueprint(orders_bp)

    return app


# ---- 启动入口 ----
app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
