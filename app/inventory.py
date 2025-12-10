from flask import render_template, request, redirect, url_for, flash, jsonify, current_app
from flask_login import current_user, login_required
import datetime
import os
from werkzeug.utils import secure_filename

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
def inventory():
    if not current_user.is_authenticated:
        return jsonify({}), 404

    if current_user.role != 'seller':
        return jsonify({"error": "Unauthorized"}), 403

    items = Inventory.get_all_by_seller(current_user.id)
    return jsonify([item.to_dict() for item in items])


@bp.route('/inventory/view')
@login_required
def inventory_view():
    if not current_user.is_authenticated:
        return "Not logged in", 404

    if current_user.role != 'seller':
        return "Unauthorized - You are not a seller", 403

    items = Inventory.get_all_by_seller(current_user.id)
    all_products = Product.get_all(available=True)

    return render_template(
        'inventory.html',
        items=items,
        all_products=all_products
    )

# =====================================================
# Add Product to Inventory
# =====================================================

@bp.route('/inventory/add_new', methods=['POST'])
@login_required
def add_new_product():
    if current_user.role != 'seller':
        return "Unauthorized", 403

    product_name = request.form.get('product_name', '').strip()
    price = request.form.get('price', type=float)
    quantity = request.form.get('quantity', type=int)

    if not product_name:
        flash('Product name is required', 'error')
        return redirect(url_for('inventory.inventory_view'))

    if price is None or price <= 0:
        flash('Price must be greater than 0', 'error')
        return redirect(url_for('inventory.inventory_view'))

    if quantity is None or quantity < 0:
        flash('Quantity must be 0 or greater', 'error')
        return redirect(url_for('inventory.inventory_view'))

    existing_product = Product.get_by_name(product_name)

    if existing_product:
        if Inventory.check_exists(current_user.id, existing_product.id):
            flash(f'You already have "{product_name}" in your inventory. Use "Edit".', 'warning')
            return redirect(url_for('inventory.inventory_view'))

        inventory_item = Inventory.add(current_user.id, existing_product.id, quantity, price)
        if inventory_item:
            flash(f'Successfully added "{product_name}"!', 'success')
        else:
            flash('Failed to add product', 'error')

    else:
        new_product = Product.create_simple(product_name, price, available=True)

        if not new_product:
            flash('Failed to create new product', 'error')
            return redirect(url_for('inventory.inventory_view'))

        inventory_item = Inventory.add(current_user.id, new_product.id, quantity, price)

        if inventory_item:
            flash(f'Successfully created and added "{product_name}"!', 'success')
        else:
            flash('Product created but failed to add to inventory', 'error')

    return redirect(url_for('inventory.inventory_view'))


@bp.route('/inventory/add_existing', methods=['POST'])
@login_required
def add_existing_product():
    if current_user.role != 'seller':
        return "Unauthorized", 403

    product_id = request.form.get('product_id', type=int)
    price = request.form.get('price', type=float)
    quantity = request.form.get('quantity', type=int)

    if not product_id:
        flash('Please select a product', 'error')
        return redirect(url_for('inventory.inventory_view'))

    if price is None or price <= 0:
        flash('Price must be > 0', 'error')
        return redirect(url_for('inventory.inventory_view'))

    if quantity is None or quantity < 0:
        flash('Quantity must be >= 0', 'error')
        return redirect(url_for('inventory.inventory_view'))

    product = Product.get(product_id)
    if not product:
        flash('Product not found', 'error')
        return redirect(url_for('inventory.inventory_view'))

    if Inventory.check_exists(current_user.id, product_id):
        flash(f'You already have "{product.name}". Use Edit.', 'warning')
        return redirect(url_for('inventory.inventory_view'))

    inventory_item = Inventory.add(current_user.id, product_id, quantity, price)

    if inventory_item:
        flash(f'Successfully added "{product.name}"!', 'success')
    else:
        flash('Failed to add product', 'error')

    return redirect(url_for('inventory.inventory_view'))

# =====================================================
# Update Inventory Item
# =====================================================

@bp.route('/inventory/update/<int:id>', methods=['POST'])
@login_required
def update_inventory(id):
    if current_user.role != 'seller':
        return "Unauthorized", 403

    item = Inventory.get(id)

    if not item:
        flash('Inventory item not found', 'error')
        return redirect(url_for('inventory.inventory_view'))

    if item.seller_id != current_user.id:
        flash('Not authorized', 'error')
        return redirect(url_for('inventory.inventory_view'))

    quantity = request.form.get('quantity', type=int)
    price = request.form.get('price', type=float)

    if quantity is not None and quantity < 0:
        flash('Quantity cannot be negative', 'error')
        return redirect(url_for('inventory.inventory_view'))

    if price is not None and price <= 0:
        flash('Price must be greater than 0', 'error')
        return redirect(url_for('inventory.inventory_view'))

    updated_item = Inventory.update(id, quantity=quantity, price=price)

    if updated_item:
        flash('Inventory updated!', 'success')
    else:
        flash('Update failed', 'error')

    return redirect(url_for('inventory.inventory_view'))

# =====================================================
# Delete Inventory Item
# =====================================================

@bp.route('/inventory/delete/<int:id>', methods=['POST'])
@login_required
def delete_inventory(id):
    if current_user.role != 'seller':
        return "Unauthorized", 403

    item = Inventory.get(id)

    if not item:
        flash('Inventory item not found', 'error')
        return redirect(url_for('inventory.inventory_view'))

    if item.seller_id != current_user.id:
        flash('Not authorized', 'error')
        return redirect(url_for('inventory.inventory_view'))

    if Inventory.delete(id):
        flash('Removed successfully!', 'success')
    else:
        flash('Failed to delete', 'error')

    return redirect(url_for('inventory.inventory_view'))

# =====================================================
# ✅ FINAL — Upload Product Image (NO FileExistsError)
# =====================================================

@bp.route('/inventory/upload_image/<int:pid>', methods=['POST'])
@login_required
def upload_product_image(pid):

    if current_user.role != 'seller':
        return "Unauthorized", 403

    if 'image' not in request.files:
        flash("No file part", "error")
        return redirect(url_for('inventory.inventory_view'))

    file = request.files['image']

    if file.filename == '':
        flash("No selected file", "error")
        return redirect(url_for('inventory.inventory_view'))

    filename = secure_filename(file.filename)

    upload_folder = os.path.join(
        current_app.root_path, 'static', 'images', 'uploads'
    )

    # ✅ ✅ ✅ 【关键修复点就在这里】
    if not os.path.exists(upload_folder):
        os.makedirs(upload_folder)

    save_path = os.path.join(upload_folder, filename)
    file.save(save_path)

    image_url = f"images/uploads/{filename}"
    Product.update_image(pid, image_url)

    flash("Image uploaded successfully!", "success")
    return redirect(url_for('inventory.inventory_view'))
