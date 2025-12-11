from flask import Blueprint, render_template, abort
from flask_login import login_required, current_user
from .models.order import Order
from .models.order import OrderItem

bp = Blueprint('orders', __name__, url_prefix='/orders')

@bp.route('/<int:order_id>')
@login_required
def order_detail(order_id):

    order = Order.get(order_id)
    if not order:
        abort(404)

    # 🔥 buyer only sees his own order
    if order.buyer_id != current_user.id:
        return "Unauthorized", 403

    items = OrderItem.get_all_by_order(order_id)

    return render_template(
        'buyer_order_detail.html',
        order=order,
        items=items
    )
