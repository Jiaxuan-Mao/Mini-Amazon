from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import current_user, login_required

from .models import Order, OrderItem
from app.models.feedback import Feedback   # ⭐ 必须加上这一行！

bp = Blueprint('orders', __name__, url_prefix='/orders')


# =============================
# BUYER — View order detail
# =============================
@bp.route('/<int:order_id>')
@login_required
def buyer_order_detail(order_id):

    order = Order.get(order_id)
    if not order:
        flash("Order not found", "danger")
        return redirect(url_for("users.get_user_purchases", user_id=current_user.id))

    # only buyer can see their own order
    if order.buyer_id != current_user.id:
        return "Unauthorized", 403

    # All items in this order
    items = OrderItem.get_all_by_order(order_id)

    # =============================
    # ⭐ Collect product_ids & seller_ids
    # =============================
    product_ids = {item.product_id for item in items}
    seller_ids = {item.seller_id for item in items}

    # =============================
    # ⭐ Build feedback maps
    # =============================
    product_feedback_map = {}   # product_id → Feedback
    seller_feedback_map = {}    # seller_id → Feedback

    # product reviews (by this buyer)
    for pid in product_ids:
        fb = Feedback.get_user_product_feedback(current_user.id, pid)
        if fb:
            product_feedback_map[pid] = fb

    # seller reviews (by this buyer)
    for sid in seller_ids:
        fb = Feedback.get_user_seller_feedback(current_user.id, sid)
        if fb:
            seller_feedback_map[sid] = fb

    # compatibility (unused now, but safe to keep)
    seller_reviewed = set(seller_feedback_map.keys())

    # =============================
    # render template
    # =============================
    return render_template(
        "buyer_order_detail.html",
        order=order,
        items=items,
        product_feedback_map=product_feedback_map,
        seller_feedback_map=seller_feedback_map,
        seller_reviewed=seller_reviewed
    )
