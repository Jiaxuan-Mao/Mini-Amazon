from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import current_user, login_required
from .models import Order, OrderItem

bp = Blueprint('orders', __name__, url_prefix='/orders')


# =============================
# BUYER — View order detail
# =============================
@bp.route('/<int:order_id>')
@login_required
def buyer_order_detail(order_id):

    # 获取订单
    order = Order.get(order_id)
    if not order:
        flash("Order not found", "danger")
        return redirect(url_for("users.get_user_purchases", user_id=current_user.id))

    # ⭐ FIX：检查 buyer_id，而不是 user_id（你的 Orders 表字段是 buyer_id）
    if order.buyer_id != current_user.id:
        return "Unauthorized", 403

    # 获取所有 order items
    items = OrderItem.get_all_by_order(order_id)

    return render_template(
        "buyer_order_detail.html",
        order=order,
        items=items
    )
