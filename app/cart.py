# app/cart.py
from flask import Blueprint, jsonify, request, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from .models.cart import Cart

bp = Blueprint('cart', __name__)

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

    # Check inventory availability
    from app.models.inventory import Inventory
    inv = Inventory.get(inventory_id)
    if not inv:
        flash("Inventory item not found.", "error")
        return redirect(request.referrer or url_for("cart.get_my_cart"))
    
    if qty > inv.quantity:
        flash(f"Not enough stock. Available: {inv.quantity}", "error")
        return redirect(request.referrer or url_for("cart.get_my_cart"))

    Cart.update_qty(uid, inventory_id, qty)
    flash("Quantity updated successfully.", "success")
    return redirect(request.referrer or url_for("cart.get_my_cart"))

@bp.post("/cart/<int:inventory_id>/toggle-save")
@login_required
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
def remove_item(inventory_id: int):
    try:
        uid = _current_uid_int()
    except (TypeError, ValueError):
        flash("Invalid user id.", "error")
        return redirect(url_for("cart.get_my_cart"))

    Cart.remove_item(uid, inventory_id)
    return redirect(request.referrer or url_for("cart.get_my_cart"))

@bp.post("/cart/add")
@login_required
def add_to_cart():
    """Add item to cart from product detail page"""
    try:
        uid = _current_uid_int()
    except (TypeError, ValueError):
        flash("Invalid user id.", "error")
        return redirect(request.referrer or url_for("index.index"))

    inventory_id = request.form.get("inventory_id", type=int)
    qty = request.form.get("qty", type=int, default=1)

    if not inventory_id or not qty or qty <= 0:
        flash("Invalid quantity or inventory ID.", "error")
        return redirect(request.referrer or url_for("index.index"))

    # Check inventory availability
    from app.models.inventory import Inventory
    inv = Inventory.get(inventory_id)
    if not inv:
        flash("Inventory item not found.", "error")
        return redirect(request.referrer or url_for("index.index"))

    # Check if user is trying to buy from themselves
    if inv.seller_id == uid:
        flash("You cannot add your own products to cart.", "error")
        return redirect(request.referrer or url_for("index.index"))

    # Check available quantity
    current_cart_qty = 0
    cart_items = Cart.get_cart_for_user(uid, saved_for_later=False)
    for item in cart_items:
        if item.inventory_id == inventory_id:
            current_cart_qty = item.qty
            break

    if current_cart_qty + qty > inv.quantity:
        flash(f"Not enough stock. Available: {inv.quantity}, Requested: {current_cart_qty + qty}", "error")
        return redirect(request.referrer or url_for("index.index"))

    try:
        Cart.add_item(uid, inventory_id, qty)
        flash(f"Added {qty} item(s) to cart!", "success")
    except Exception as e:
        flash(f"Error adding to cart: {str(e)}", "error")

    return redirect(request.referrer or url_for("cart.get_my_cart"))

# ========== 原有 JSON API（保留） ==========
@bp.route('/api/cart', methods=['GET'], endpoint='get_my_cart_api')
@login_required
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
def get_user_cart_api(user_id: int):
    return get_my_cart_api()

@bp.post("/cart/checkout")
@login_required
def checkout():
    """Checkout cart and create purchases"""
    try:
        uid = _current_uid_int()
    except (TypeError, ValueError):
        flash("Invalid user id.", "error")
        return redirect(url_for("cart.get_my_cart"))

    result = Cart.checkout(uid)
    
    if result['success']:
        flash(result['message'], "success")
        # Redirect to purchase history or index
        return redirect(url_for("index.index"))
    else:
        flash(result['message'], "error")
        return redirect(url_for("cart.get_my_cart"))
