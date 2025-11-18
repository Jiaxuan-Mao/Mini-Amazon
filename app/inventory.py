from flask import render_template
from flask_login import current_user
import datetime

from .models.product import Product
from .models.purchase import Purchase
from .models.inventory import Inventory

from flask import Blueprint,jsonify
bp = Blueprint('inventory', __name__)


@bp.route('/inventory')
def inventory():
    """
    Get inventory for current logged-in seller.
    Milestone 3 required endpoint: returns seller's inventory in JSON format.
    
    Returns:
        JSON array of inventory items if user is authenticated
        404 error if user is not logged in
    """
    # Check if user is logged in
    #print("Current user id:", current_user.id)
    if not current_user.is_authenticated:
        return jsonify({}), 404
    
    # Get all inventory items for current user (acting as seller)
    items = Inventory.get_all_by_seller(current_user.id)
    
    # Convert to dictionaries using to_dict() method
    return jsonify([item.to_dict() for item in items])

#html page endpoint
@bp.route('/inventory/view')
def inventory_view():
    if not current_user.is_authenticated:
        return "Not logged in", 404
    items = Inventory.get_all_by_seller(current_user.id)
    return render_template('inventory.html', items=items)