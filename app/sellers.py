from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import current_user, login_required
from .models import Order, OrderItem
from flask import current_app as app

bp = Blueprint('sellers', __name__, url_prefix='/sellers')


# =====================================================
# Order Fulfillment - View All Orders
# =====================================================

@bp.route('/orders')
@login_required
def view_orders():
    """
    Show ALL order items related to the current seller.
    """

    if current_user.role != 'seller':
        return "Unauthorized - You are not a seller", 403

    status_filter = request.args.get('status', None)

    if status_filter and status_filter not in ['pending', 'fulfilled']:
        status_filter = None

    # Items matching the filter
    order_items = OrderItem.get_all_by_seller(current_user.id, status=status_filter)

    # Counts
    all_items = OrderItem.get_all_by_seller(current_user.id)
    pending_count = sum(1 for item in all_items if item.fulfillment_status == 'pending')
    fulfilled_count = sum(1 for item in all_items if item.fulfillment_status == 'fulfilled')

    return render_template(
        'seller_orders.html',
        order_items=order_items,
        status_filter=status_filter,
        pending_count=pending_count,
        fulfilled_count=fulfilled_count
    )


# =====================================================
# Seller Order Detail — NOW includes buyer info
# =====================================================

@bp.route('/orders/<int:order_id>')
@login_required
def order_detail(order_id):

    if current_user.role != 'seller':
        return "Unauthorized", 403

    order = Order.get(order_id)

    if not order:
        flash('Order not found', 'error')
        return redirect(url_for('sellers.view_orders'))

    # All items in this order
    all_order_items = OrderItem.get_all_by_order(order_id)
    seller_items = [item for item in all_order_items if item.seller_id == current_user.id]

    if not seller_items:
        flash('You have no items in this order', 'error')
        return redirect(url_for('sellers.view_orders'))

    # Calculate seller total
    seller_total = sum(float(item.unit_price) * item.quantity for item in seller_items)

    # ===============================
    # ⭐ GET BUYER INFO
    # ===============================
    buyer_row = app.db.execute('''
        SELECT firstname, lastname, address
        FROM Users
        WHERE id = :uid
    ''', uid=order.buyer_id)

    if buyer_row:
        buyer_first, buyer_last, address = buyer_row[0]
        buyer_name = f"{buyer_first} {buyer_last}"
        buyer_address = address if address else "No address provided"
    else:
        buyer_name = "Unknown"
        buyer_address = "Unknown"

    # Render final detail page
    return render_template(
        'seller_order_detail.html',
        order=order,
        order_items=seller_items,
        seller_total=seller_total,
        buyer_name=buyer_name,
        buyer_address=buyer_address
    )


# =====================================================
# Fulfill an Order Item — stay on same page
# =====================================================

@bp.route('/fulfill/<int:item_id>', methods=['POST'])
@login_required
def fulfill_item(item_id):

    if current_user.role != 'seller':
        return "Unauthorized", 403

    item = OrderItem.get(item_id)

    if not item:
        flash('Order item not found', 'error')
        return redirect(url_for('sellers.view_orders'))

    if item.seller_id != current_user.id:
        flash('Not authorized', 'error')
        return redirect(url_for('sellers.view_orders'))

    if item.fulfillment_status == 'fulfilled':
        flash('Already fulfilled', 'warning')
        return redirect(url_for('sellers.order_detail', order_id=item.order_id))

    updated_item = OrderItem.fulfill(item_id)

    if updated_item:
        flash(f'Successfully fulfilled: {updated_item.product_name}', 'success')

        if OrderItem.check_order_fully_fulfilled(item.order_id):
            flash(f'Order #{item.order_id} fully fulfilled!', 'info')
    else:
        flash('Failed to fulfill item', 'error')

    # ⭐ STAY on the SAME ORDER page
    return redirect(url_for('sellers.order_detail', order_id=item.order_id))


# =====================================================
# Undo Fulfillment — stay on same page
# =====================================================

@bp.route('/unfulfill/<int:item_id>', methods=['POST'])
@login_required
def unfulfill_item(item_id):

    if current_user.role != 'seller':
        return "Unauthorized", 403

    item = OrderItem.get(item_id)

    if not item:
        flash('Order item not found', 'error')
        return redirect(url_for('sellers.view_orders'))

    if item.seller_id != current_user.id:
        flash('Not authorized', 'error')
        return redirect(url_for('sellers.view_orders'))

    if item.fulfillment_status == 'pending':
        flash('Already pending', 'warning')
        return redirect(url_for('sellers.order_detail', order_id=item.order_id))

    try:
        app.db.execute('''
            UPDATE OrderItems
            SET fulfillment_status = 'pending',
                fulfilled_at = NULL
            WHERE id = :id
        ''', id=item_id)

        flash(f'Marked as pending: {item.product_name}', 'success')

    except Exception:
        flash('Failed to unfulfill item', 'error')

    # ⭐ STAY on the SAME ORDER PAGE
    return redirect(url_for('sellers.order_detail', order_id=item.order_id))


# =====================================================
# JSON API
# =====================================================

@bp.route('/api/orders')
@login_required
def api_orders():

    if current_user.role != 'seller':
        return jsonify({"error": "Unauthorized"}), 403

    status_filter = request.args.get('status', None)

    if status_filter and status_filter not in ['pending', 'fulfilled']:
        status_filter = None

    order_items = OrderItem.get_all_by_seller(current_user.id, status=status_filter)

    return jsonify([item.to_dict() for item in order_items])


@bp.route('/api/fulfill/<int:item_id>', methods=['POST'])
@login_required
def api_fulfill_item(item_id):

    if current_user.role != 'seller':
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403

    item = OrderItem.get(item_id)

    if not item:
        return jsonify({'success': False, 'error': 'Order item not found'}), 404

    if item.seller_id != current_user.id:
        return jsonify({'success': False, 'error': 'Not authorized'}), 403

    if item.fulfillment_status == 'fulfilled':
        return jsonify({'success': False, 'error': 'Already fulfilled'}), 400

    updated_item = OrderItem.fulfill(item_id)

    if updated_item:
        return jsonify({
            'success': True,
            'message': 'Item fulfilled',
            'item': updated_item.to_dict(),
            'order_fully_fulfilled': OrderItem.check_order_fully_fulfilled(item.order_id)
        })
    else:
        return jsonify({'success': False, 'error': 'Failed to fulfill item'}), 500
