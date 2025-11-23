# app/cart.py
from flask import Blueprint, jsonify, request, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from .models.cart import Cart
from .models.order import Order, OrderItem
from .models.inventory import Inventory
from .decorators import buyer_required

bp = Blueprint('cart', __name__, url_prefix='/cart')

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

# ========== 页面：/cart ==========
# 关键：把 endpoint 改成 get_my_cart，这样和模板里的 url_for('cart.get_my_cart') 一致
@bp.get("/cart", endpoint="get_my_cart")
@login_required
@buyer_required
def cart_page():
    saved_for_later = request.args.get('saved', 'false').lower() == 'true'
    try:
        uid = _current_uid_int()
        if uid < 0:
            raise ValueError
    except (TypeError, ValueError):
        flash("Invalid user id.", "error")
        return redirect(url_for("index.index"))

    items = Cart.get_cart_for_user(uid, saved_for_later=saved_for_later)
    total = sum(i.product_price * i.qty for i in items)

    in_cart_count = len(Cart.get_cart_for_user(uid, saved_for_later=False))
    saved_count   = len(Cart.get_cart_for_user(uid, saved_for_later=True))

    return render_template(
        "cart.html",
        items=items,
        total=total,
        saved_for_later=saved_for_later,
        in_cart_count=in_cart_count,
        saved_count=saved_count
    )

@bp.post("/cart/<int:inventory_id>/qty")
@login_required
@buyer_required
def update_qty(inventory_id: int):
    try:
        uid = _current_uid_int()
    except (TypeError, ValueError):
        flash("Invalid user id.", "error")
        return redirect(url_for("cart.get_my_cart"))

    qty = request.form.get("qty", type=int)
    if not qty or qty <= 0:
        flash("Quantity must be a positive integer.", "error")
        return redirect(request.referrer or url_for("cart.get_my_cart"))

    Cart.update_qty(uid, inventory_id, qty)
    return redirect(request.referrer or url_for("cart.get_my_cart"))

@bp.post("/cart/<int:inventory_id>/toggle-save")
@login_required
@buyer_required
def toggle_save(inventory_id: int):
    try:
        uid = _current_uid_int()
    except (TypeError, ValueError):
        flash("Invalid user id.", "error")
        return redirect(url_for("cart.get_my_cart"))

    target_saved = request.form.get("target", "false").lower() == "true"
    Cart.set_saved_for_later(uid, inventory_id, target_saved)
    return redirect(url_for("cart.get_my_cart", saved=target_saved))

@bp.post("/cart/<int:inventory_id>/remove")
@login_required
@buyer_required
def remove_item(inventory_id: int):
    try:
        uid = _current_uid_int()
    except (TypeError, ValueError):
        flash("Invalid user id.", "error")
        return redirect(url_for("cart.get_my_cart"))

    Cart.remove_item(uid, inventory_id)
    return redirect(request.referrer or url_for("cart.get_my_cart"))

# ========== 原有 JSON API（保留） ==========
@bp.route('/api/cart', methods=['GET'], endpoint='get_my_cart_api')
@login_required
@buyer_required
def get_my_cart_api():
    try:
        uid = _current_uid_int()
        if uid < 0:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({"error": "invalid user id"}), 400

    saved_for_later = request.args.get('saved', 'false').lower() == 'true'
    cart_items = Cart.get_cart_for_user(uid, saved_for_later=saved_for_later)

    return jsonify({
        "user_id": uid,
        "item_count": len(cart_items),
        "saved_for_later": saved_for_later,
        "cart": _serialize_cart_items(cart_items)
    }), 200

@bp.route('/api/users/<int:user_id>/cart', methods=['GET'], endpoint='get_user_cart_api')
@login_required
@buyer_required
def get_user_cart_api(user_id: int):
    return get_my_cart_api()


@bp.route('/add', methods=['POST'])
@login_required
@buyer_required
def add():
    inventory_id = request.form.get('inventory_id', type=int)
    qty = request.form.get('qty', type=int)

    if not inventory_id or not qty:
        return redirect(request.referrer)

    Cart.add_item(current_user.id, inventory_id, qty)

    return redirect(request.referrer)


# ========== CHECKOUT ==========
@bp.route('/checkout', methods=['POST'])
@login_required
@buyer_required
def checkout():
    """
    Process checkout: create order, order items, update inventory, clear cart.
    """
    try:
        uid = _current_uid_int()
        if uid < 0:
            raise ValueError
    except (TypeError, ValueError):
        flash("Invalid user id.", "error")
        return redirect(url_for("cart.get_my_cart"))

    # Get cart items (only items not saved for later)
    cart_items = Cart.get_cart_for_user(uid, saved_for_later=False)
    
    if not cart_items:
        flash("Your cart is empty!", "warning")
        return redirect(url_for("cart.get_my_cart"))

    # Validate inventory availability for all items
    unavailable_items = []
    for item in cart_items:
        if not Inventory.check_availability(item.inventory_id, item.qty):
            inv = Inventory.get(item.inventory_id)
            available_qty = inv.quantity if inv else 0
            unavailable_items.append({
                'name': item.product_name,
                'requested': item.qty,
                'available': available_qty
            })

    if unavailable_items:
        error_msg = "Some items are no longer available in the requested quantities:\n"
        for item in unavailable_items:
            error_msg += f"- {item['name']}: requested {item['requested']}, available {item['available']}\n"
        flash(error_msg, "error")
        return redirect(url_for("cart.get_my_cart"))

    # Calculate total
    total = sum(item.product_price * item.qty for item in cart_items)

    # Create order
    order = Order.create(buyer_id=uid, total_amount=total, order_status='pending')
    if not order:
        flash("Failed to create order. Please try again.", "error")
        return redirect(url_for("cart.get_my_cart"))

    # Create order items and update inventory
    order_items = []
    for item in cart_items:
        # Create order item
        order_item = OrderItem.create(
            order_id=order.id,
            inventory_id=item.inventory_id,
            product_id=item.product_id,
            seller_id=item.seller_id,
            quantity=item.qty,
            unit_price=item.product_price
        )
        
        if not order_item:
            flash(f"Failed to create order item for {item.product_name}. Order cancelled.", "error")
            # TODO: Rollback order if needed
            return redirect(url_for("cart.get_my_cart"))

        # Deduct inventory
        if not Inventory.deduct_quantity(item.inventory_id, item.qty):
            flash(f"Failed to update inventory for {item.product_name}. Order cancelled.", "error")
            # TODO: Rollback order if needed
            return redirect(url_for("cart.get_my_cart"))

        order_items.append(order_item)

    # Clear cart (only items not saved for later)
    Cart.clear(uid)

    # Redirect to order confirmation
    flash(f"Order #{order.id} placed successfully! Total: ${total:.2f}", "success")
    return redirect(url_for("cart.checkout_confirmation", order_id=order.id))


@bp.route('/checkout/confirmation/<int:order_id>')
@login_required
@buyer_required
def checkout_confirmation(order_id):
    """
    Show order confirmation page.
    """
    try:
        uid = _current_uid_int()
    except (TypeError, ValueError):
        flash("Invalid user id.", "error")
        return redirect(url_for("index.index"))

    # Get order
    order = Order.get(order_id)
    if not order or order.buyer_id != uid:
        flash("Order not found.", "error")
        return redirect(url_for("index.index"))

    # Get order items
    order_items = OrderItem.get_all_by_order(order_id)

    return render_template(
        "checkout_confirmation.html",
        order=order,
        order_items=order_items
    )