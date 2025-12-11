# app/cart.py
from flask import Blueprint, jsonify, request, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from flask import current_app
from .models.cart import Cart
from .models.order import Order, OrderItem
from .models.inventory import Inventory

bp = Blueprint('cart', __name__, url_prefix='/cart')


# ===================== 工具函数 =====================

def _serialize_cart_items(cart_items):
    return [{
        "product_id": item.product_id,
        "product_name": item.product_name,
        "seller_name": item.seller_name,
        "quantity": item.qty,
        "price": float(item.product_price),
        "is_saved_for_later": bool(item.is_saved_for_later),
    } for item in cart_items]


def _current_uid_int():
    raw_uid = getattr(current_user, "id", None)
    if raw_uid is None:
        raw_uid = current_user.get_id()
    return int(raw_uid)


# ===================== 购物车页面 =====================

@bp.get("/", endpoint="get_my_cart")
@login_required
def cart_page():
    saved_for_later = request.args.get('saved', 'false').lower() == 'true'

    try:
        uid = _current_uid_int()
    except Exception:
        flash("Invalid user id.", "error")
        return redirect(url_for("index.index"))

    items = Cart.get_cart_for_user(uid, saved_for_later=saved_for_later)
    total = sum(i.product_price * i.qty for i in items)

    in_cart_count = len(Cart.get_cart_for_user(uid, saved_for_later=False))
    saved_count = len(Cart.get_cart_for_user(uid, saved_for_later=True))

    return render_template(
        "cart.html",
        items=items,
        total=total,
        saved_for_later=saved_for_later,
        in_cart_count=in_cart_count,
        saved_count=saved_count
    )


# ===================== 更新数量 =====================

@bp.post("/<int:inventory_id>/qty")
@login_required
def update_qty(inventory_id: int):
    try:
        uid = _current_uid_int()
    except Exception:
        flash("Invalid user id.", "error")
        return redirect(url_for("cart.get_my_cart"))

    qty = request.form.get("qty", type=int)
    if not qty or qty <= 0:
        flash("Quantity must be positive.", "error")
        return redirect(request.referrer or url_for("cart.get_my_cart"))

    Cart.update_qty(uid, inventory_id, qty)
    return redirect(request.referrer or url_for("cart.get_my_cart"))


# ===================== 保存稍后再买 =====================

@bp.post("/<int:inventory_id>/toggle-save")
@login_required
def toggle_save(inventory_id: int):
    try:
        uid = _current_uid_int()
    except Exception:
        flash("Invalid user id.", "error")
        return redirect(url_for("cart.get_my_cart"))

    target_saved = request.form.get("target", "false").lower() == "true"
    Cart.set_saved_for_later(uid, inventory_id, target_saved)

    return redirect(url_for("cart.get_my_cart", saved=target_saved))


# ===================== 删除商品 =====================

@bp.post("/<int:inventory_id>/remove")
@login_required
def remove_item(inventory_id: int):
    try:
        uid = _current_uid_int()
    except Exception:
        flash("Invalid user id.", "error")
        return redirect(url_for("cart.get_my_cart"))

    Cart.remove_item(uid, inventory_id)
    return redirect(request.referrer or url_for("cart.get_my_cart"))


# ===================== API =====================

@bp.route('/api/cart', methods=['GET'])
@login_required
def get_my_cart_api():
    try:
        uid = _current_uid_int()
    except Exception:
        return jsonify({"error": "invalid user id"}), 400

    saved_for_later = request.args.get('saved', 'false').lower() == 'true'
    cart_items = Cart.get_cart_for_user(uid, saved_for_later=saved_for_later)

    return jsonify({
        "user_id": uid,
        "item_count": len(cart_items),
        "saved_for_later": saved_for_later,
        "cart": _serialize_cart_items(cart_items)
    }), 200


# ===================== 加入购物车 =====================

@bp.route('/add', methods=['POST'])
@login_required
def add():
    inventory_id = request.form.get('inventory_id', type=int)
    qty = request.form.get('qty', type=int)

    if not inventory_id or not qty:
        flash("Invalid inventory ID or quantity", "error")
        return redirect(request.referrer)

    try:
        Cart.add_item(current_user.id, inventory_id, qty)
        flash("Item added!", "success")
    except ValueError as e:
        flash(str(e), "error")
    except Exception as e:
        flash(f"Error adding: {str(e)}", "error")

    return redirect(request.referrer)


# ===================== Checkout（含余额校验 + 红色提示） =====================

@bp.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    try:
        uid = _current_uid_int()
    except Exception:
        flash("Invalid user id.", "error")
        return redirect(url_for("cart.get_my_cart"))

    # ---------- GET：显示结算页面 ----------
    if request.method == 'GET':
        items = Cart.get_cart_for_user(uid, saved_for_later=False)

        if not items:
            flash("Your cart is empty.", "warning")
            return redirect(url_for("cart.get_my_cart"))

        total = sum(i.product_price * i.qty for i in items)

        # 余额
        row = current_app.db.execute(
            "SELECT balance FROM Users WHERE id = :uid",
            uid=uid
        )
        balance = float(row[0][0]) if row else 0

        return render_template(
            "checkout.html",
            items=items,
            total=total,
            balance=balance,
            shortage=None
        )

    # ---------- POST：执行结算 ----------
    items = Cart.get_cart_for_user(uid, saved_for_later=False)
    if not items:
        flash("Your cart is empty.", "warning")
        return redirect(url_for("cart.get_my_cart"))

    total = sum(i.product_price * i.qty for i in items)

    # 查询余额
    row = current_app.db.execute(
        "SELECT balance FROM Users WHERE id = :uid",
        uid=uid
    )
    balance = float(row[0][0]) if row else 0

    # ---------- 余额不足：返回 checkout.html + 红色提示 ----------
    if balance < total:
        shortage = total - balance
        flash(f"Insufficient balance. You need ${shortage:.2f} more.", "danger")

        return render_template(
            "checkout.html",
            items=items,
            total=total,
            balance=balance,
            shortage=shortage
        )

    # ---------- 余额够：扣钱 ----------
    current_app.db.execute(
        "UPDATE Users SET balance = balance - :amt WHERE id = :uid",
        amt=total,
        uid=uid
    )

    # ---------- 创建订单 ----------
    from .models.order import Order

    try:
        order = Order.create_from_cart(uid)
        flash(f"Order #{order.id} placed! Total: ${order.total_amount:.2f}", "success")
        return redirect(url_for("users.get_user_purchases", user_id=uid))

    except Exception as e:
        flash(f"Checkout error: {str(e)}", "error")
        return redirect(url_for("cart.get_my_cart"))
