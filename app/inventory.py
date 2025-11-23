from flask import render_template, request, redirect, url_for, flash, jsonify
from flask_login import current_user, login_required
from .decorators import seller_required
import datetime

from .models.product import Product
from .models.purchase import Purchase
from .models.inventory import Inventory

from flask import Blueprint
bp = Blueprint('inventory', __name__)


# =====================================================
# View Inventory - JSON and HTML
# =====================================================

@bp.route('/inventory')
@login_required
@seller_required
def inventory():
    """
    Get inventory for current logged-in seller.
    Milestone 3 required endpoint: returns seller's inventory in JSON format.
    
    Returns:
        JSON array of inventory items if user is authenticated
        404 error if user is not logged in
    """
    if not current_user.is_authenticated:
        return jsonify({}), 404
    
    # Get all inventory items for current user (acting as seller)
    items = Inventory.get_all_by_seller(current_user.id)
    
    # Convert to dictionaries using to_dict() method
    return jsonify([item.to_dict() for item in items])


@bp.route('/inventory/view')
@login_required
@seller_required
def inventory_view():
    """
    HTML page for viewing and managing inventory.
    Shows all inventory items with add/edit/delete functionality.
    """
    if not current_user.is_authenticated:
        return "Not logged in", 404
    
    # Get seller's inventory
    items = Inventory.get_all_by_seller(current_user.id)
    
    # Get all available products for "Add Existing Product" dropdown
    all_products = Product.get_all(available=True)
    
    return render_template('inventory.html', 
                          items=items,
                          all_products=all_products)


# =====================================================
# Add Product to Inventory
# =====================================================

@bp.route('/inventory/add_new', methods=['POST'])
@login_required
@seller_required
def add_new_product():
    """
    Create a new product and add it to seller's inventory.
    This is a one-step process: create product + add to inventory.
    """
    # Get form data
    product_name = request.form.get('product_name', '').strip()
    price = request.form.get('price', type=float)
    quantity = request.form.get('quantity', type=int)
    
    # Validate input
    if not product_name:
        flash('Product name is required', 'error')
        return redirect(url_for('inventory.inventory_view'))
    
    if price is None or price <= 0:
        flash('Price must be greater than 0', 'error')
        return redirect(url_for('inventory.inventory_view'))
    
    if quantity is None or quantity < 0:
        flash('Quantity must be 0 or greater', 'error')
        return redirect(url_for('inventory.inventory_view'))
    
    # Check if product already exists
    existing_product = Product.get_by_name(product_name)
    
    if existing_product:
        # Product exists, check if seller already has it in inventory
        if Inventory.check_exists(current_user.id, existing_product.id):
            flash(f'You already have "{product_name}" in your inventory. Use "Edit" to update it.', 'warning')
            return redirect(url_for('inventory.inventory_view'))
        
        # Add existing product to inventory
        inventory_item = Inventory.add(current_user.id, existing_product.id, quantity, price)
        if inventory_item:
            flash(f'Successfully added existing product "{product_name}" to your inventory!', 'success')
        else:
            flash('Failed to add product to inventory', 'error')
    else:
        # Create new product
        new_product = Product.create(product_name, price, available=True)
        
        if not new_product:
            flash('Failed to create new product', 'error')
            return redirect(url_for('inventory.inventory_view'))
        
        # Add new product to inventory
        inventory_item = Inventory.add(current_user.id, new_product.id, quantity, price)
        
        if inventory_item:
            flash(f'Successfully created and added "{product_name}" to your inventory!', 'success')
        else:
            flash('Product created but failed to add to inventory', 'error')
    
    return redirect(url_for('inventory.inventory_view'))


@bp.route('/inventory/add_existing', methods=['POST'])
@login_required
@seller_required
def add_existing_product():
    """
    Add an existing product to seller's inventory.
    Seller can set their own price for the product.
    """
    # Get form data
    product_id = request.form.get('product_id', type=int)
    price = request.form.get('price', type=float)
    quantity = request.form.get('quantity', type=int)
    
    # Validate input
    if not product_id:
        flash('Please select a product', 'error')
        return redirect(url_for('inventory.inventory_view'))
    
    if price is None or price <= 0:
        flash('Price must be greater than 0', 'error')
        return redirect(url_for('inventory.inventory_view'))
    
    if quantity is None or quantity < 0:
        flash('Quantity must be 0 or greater', 'error')
        return redirect(url_for('inventory.inventory_view'))
    
    # Check if product exists
    product = Product.get(product_id)
    if not product:
        flash('Product not found', 'error')
        return redirect(url_for('inventory.inventory_view'))
    
    # Check if seller already has this product in inventory
    if Inventory.check_exists(current_user.id, product_id):
        flash(f'You already have "{product.name}" in your inventory. Use "Edit" to update it.', 'warning')
        return redirect(url_for('inventory.inventory_view'))
    
    # Add to inventory
    inventory_item = Inventory.add(current_user.id, product_id, quantity, price)
    
    if inventory_item:
        flash(f'Successfully added "{product.name}" to your inventory!', 'success')
    else:
        flash('Failed to add product to inventory', 'error')
    
    return redirect(url_for('inventory.inventory_view'))


# =====================================================
# Update Inventory Item
# =====================================================

@bp.route('/inventory/update/<int:id>', methods=['POST'])
@login_required
@seller_required
def update_inventory(id):
    """
    Update quantity and/or price for an inventory item.
    Only the seller who owns the inventory item can update it.
    """
    # Get the inventory item
    item = Inventory.get(id)
    
    if not item:
        flash('Inventory item not found', 'error')
        return redirect(url_for('inventory.inventory_view'))
    
    # Verify that this item belongs to the current seller
    if item.seller_id != current_user.id:
        flash('You are not authorized to modify this item', 'error')
        return redirect(url_for('inventory.inventory_view'))
    
    # Get form data
    quantity = request.form.get('quantity', type=int)
    price = request.form.get('price', type=float)
    
    # Validate input
    if quantity is not None and quantity < 0:
        flash('Quantity cannot be negative', 'error')
        return redirect(url_for('inventory.inventory_view'))
    
    if price is not None and price <= 0:
        flash('Price must be greater than 0', 'error')
        return redirect(url_for('inventory.inventory_view'))
    
    # Update inventory
    updated_item = Inventory.update(id, quantity=quantity, price=price)
    
    if updated_item:
        flash('Inventory updated successfully!', 'success')
    else:
        flash('Failed to update inventory', 'error')
    
    return redirect(url_for('inventory.inventory_view'))


# =====================================================
# Delete Inventory Item
# =====================================================

@bp.route('/inventory/delete/<int:id>', methods=['POST'])
@login_required
@seller_required
def delete_inventory(id):
    """
    Remove a product from seller's inventory.
    Only the seller who owns the inventory item can delete it.
    """
    # Get the inventory item
    item = Inventory.get(id)
    
    if not item:
        flash('Inventory item not found', 'error')
        return redirect(url_for('inventory.inventory_view'))
    
    # Verify that this item belongs to the current seller
    if item.seller_id != current_user.id:
        flash('You are not authorized to delete this item', 'error')
        return redirect(url_for('inventory.inventory_view'))
    
    # Delete from inventory
    if Inventory.delete(id):
        flash('Product removed from inventory successfully!', 'success')
    else:
        flash('Failed to remove product from inventory', 'error')
    
    return redirect(url_for('inventory.inventory_view'))