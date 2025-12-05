from flask import Blueprint, render_template, request
from flask_login import current_user

from app.models.product import Product
from app.models.inventory import Inventory

bp = Blueprint('top', __name__, url_prefix='/top')


@bp.route('/', methods=['GET'])
def top_products():
    """
    Top page supporting 3 modes:
    mode = 'expensive' (default), 'cheap', 'sales'
    k = number of products to show
    """

    mode = request.args.get("mode", "expensive")   # default: expensive
    k = request.args.get("k", default=10, type=int)
    k = min(max(k, 1), 100)

    # -----------------------------------------------------
    # Fetch all products (we only need simple data)
    # -----------------------------------------------------
    products = Product.search()   # basic list

    # Remove products without sellers
    products = [p for p in products if Inventory.has_seller(p.id)]

    # -----------------------------------------------------
    #  Sorting logic
    # -----------------------------------------------------
    if mode == "cheap":
        products.sort(key=lambda p: p.price)
    elif mode == "sales":
        # sort by sales descending
        products.sort(key=lambda p: (p.review_count or 0), reverse=True)
    else:
        # default: expensive
        products.sort(key=lambda p: p.price, reverse=True)

    # take top K
    products = products[:k]

    return render_template(
        "top.html",
        products=products,
        k=k,
        mode=mode
    )
