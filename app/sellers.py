from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import current_user, login_required
from .models import Order, OrderItem
from .decorators import seller_required
from flask import current_app as app

bp = Blueprint('sellers', __name__, url_prefix='/sellers')


# =====================================================
# Order Fulfillment - View Orders
# =====================================================

@bp.route('/orders')
@login_required
@seller_required
def view_orders():
    """
    View all orders for the current seller.
    Shows both pending and fulfilled orders.
    This is the main order fulfillment page for sellers.
    """
    # Get filter parameter from URL (?status=pending or ?status=fulfilled)
    status_filter = request.args.get('status', None)
    
    # Validate status filter
    if status_filter and status_filter not in ['pending', 'fulfilled']:
        status_filter = None
    
    # Get order items for this seller
    order_items = OrderItem.get_all_by_seller(current_user.id, status=status_filter)
    
    # Count statistics
    all_items = OrderItem.get_all_by_seller(current_user.id)
    pending_count = sum(1 for item in all_items if item.fulfillment_status == 'pending')
    fulfilled_count = sum(1 for item in all_items if item.fulfillment_status == 'fulfilled')
    
    return render_template('seller_orders.html',
                          order_items=order_items,
                          status_filter=status_filter,
                          pending_count=pending_count,
                          fulfilled_count=fulfilled_count)


@bp.route('/orders/<int:order_id>')
@login_required
@seller_required
def order_detail(order_id):
    """
    View details of a specific order (only items for this seller).
    Shows buyer information and all items in this order that belong to this seller.
    """
    # Get the order
    order = Order.get(order_id)
    
    if not order:
        flash('Order not found', 'error')
        return redirect(url_for('sellers.view_orders'))
    
    # Get all items in this order that belong to the current seller
    all_order_items = OrderItem.get_all_by_order(order_id)
    seller_items = [item for item in all_order_items if item.seller_id == current_user.id]
    
    # If seller has no items in this order, redirect
    if not seller_items:
        flash('You have no items in this order', 'error')
        return redirect(url_for('sellers.view_orders'))
    
    # Calculate seller's portion of the order
    seller_total = sum(float(item.unit_price) * item.quantity for item in seller_items)
    
    return render_template('seller_order_detail.html',
                          order=order,
                          order_items=seller_items,
                          seller_total=seller_total)


# =====================================================
# Order Fulfillment - Actions
# =====================================================

@bp.route('/fulfill/<int:item_id>', methods=['POST'])
@login_required
@seller_required
def fulfill_item(item_id):
    """
    Mark an order item as fulfilled.
    This is the core action for order fulfillment.
    """
    # Get the order item
    item = OrderItem.get(item_id)
    
    if not item:
        flash('Order item not found', 'error')
        return redirect(url_for('sellers.view_orders'))
    
    # Verify that this item belongs to the current seller
    if item.seller_id != current_user.id:
        flash('You are not authorized to fulfill this item', 'error')
        return redirect(url_for('sellers.view_orders'))
    
    # Check if already fulfilled
    if item.fulfillment_status == 'fulfilled':
        flash('This item has already been fulfilled', 'warning')
        return redirect(url_for('sellers.view_orders'))
    
    # Mark as fulfilled
    updated_item = OrderItem.fulfill(item_id)
    
    if updated_item:
        flash(f'Successfully fulfilled: {updated_item.product_name}', 'success')
        
        # Check if entire order is now fulfilled
        if OrderItem.check_order_fully_fulfilled(item.order_id):
            flash(f'Order #{item.order_id} is now fully fulfilled!', 'info')
    else:
        flash('Failed to fulfill item', 'error')
    
    # Redirect back to orders page
    return redirect(url_for('sellers.view_orders'))


@bp.route('/unfulfill/<int:item_id>', methods=['POST'])
@login_required
@seller_required
def unfulfill_item(item_id):
    """
    Mark an order item as pending (undo fulfillment).
    Optional feature - allows sellers to undo accidental fulfillments.
    """
    # Get the order item
    item = OrderItem.get(item_id)
    
    if not item:
        flash('Order item not found', 'error')
        return redirect(url_for('sellers.view_orders'))
    
    # Verify that this item belongs to the current seller
    if item.seller_id != current_user.id:
        flash('You are not authorized to modify this item', 'error')
        return redirect(url_for('sellers.view_orders'))
    
    # Check if already pending
    if item.fulfillment_status == 'pending':
        flash('This item is already pending', 'warning')
        return redirect(url_for('sellers.view_orders'))
    
    # Mark as pending (unfulfill)
    try:
        app.db.execute('''
UPDATE OrderItems
SET fulfillment_status = 'pending',
    fulfilled_at = NULL
WHERE id = :id
''',
                      id=item_id)
        flash(f'Successfully marked as pending: {item.product_name}', 'success')
    except Exception as e:
        flash('Failed to unfulfill item', 'error')
        print(f"Error unfulfilling item: {str(e)}")
    
    return redirect(url_for('sellers.view_orders'))


# =====================================================
# JSON API Endpoints (for AJAX or testing)
# =====================================================

@bp.route('/api/orders')
@login_required
@seller_required
def api_orders():
    """
    JSON endpoint for seller's orders.
    Returns all order items for the current seller.
    Useful for AJAX requests or API testing.
    """
    status_filter = request.args.get('status', None)
    
    if status_filter and status_filter not in ['pending', 'fulfilled']:
        status_filter = None
    
    order_items = OrderItem.get_all_by_seller(current_user.id, status=status_filter)
    
    return jsonify([item.to_dict() for item in order_items])


@bp.route('/api/fulfill/<int:item_id>', methods=['POST'])
@login_required
@seller_required
def api_fulfill_item(item_id):
    """
    JSON endpoint for fulfilling an order item.
    Returns success/failure status in JSON format.
    """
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
            'message': 'Item fulfilled successfully',
            'item': updated_item.to_dict(),
            'order_fully_fulfilled': OrderItem.check_order_fully_fulfilled(item.order_id)
        })
    else:
        return jsonify({'success': False, 'error': 'Failed to fulfill item'}), 500