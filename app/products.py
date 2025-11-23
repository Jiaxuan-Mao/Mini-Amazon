from flask import Blueprint, render_template, request, redirect, url_for
from flask_login import current_user

from app.models.product import Product
from app.models.feedback import Feedback
from app.models.category import Category
from app.models.inventory import Inventory

bp = Blueprint('products', __name__, url_prefix='/products')


# =====================================================
# 1. 产品列表页：搜索 + 分类 + 排序 + Top-K
# =====================================================
@bp.route('/', endpoint='list_products')
def list_products():
    keyword = request.args.get('q', default='', type=str)
    category_id = request.args.get('category', type=int)
    sort = request.args.get('sort', default='', type=str)
    k = request.args.get('k', type=int)

    # -----------------------------------------
    # 使用数据库级搜索（通过 Product.search）
    # -----------------------------------------
    if keyword or category_id or sort:
        products = Product.search(
            query=keyword,
            category_id=category_id,
            sort=sort
        )
    else:
        # 默认显示所有 available 产品（含 avg_rating）
        products = Product.get_all(available=True)

    # -----------------------------------------
    # Top-K 最贵商品（数据库级 get_top_k）
    # -----------------------------------------
    top_products = None
    top_note = None
    if k and k > 0:
        k = min(k, 100)
        top_products = Product.get_top_k(k)
        top_note = f"Top {k} Most Expensive Products"

    # -----------------------------------------
    # 获取所有类别（用于下拉菜单）
    # -----------------------------------------
    categories = Category.get_all()

    return render_template(
        "products.html",
        products=products,
        categories=categories,
        keyword=keyword,
        category_id=category_id,
        sort=sort,
        top_products=top_products,
        top_note=top_note,
        k=k or ""
    )


# =====================================================
# 2. 产品详情页：信息 + sellers + reviews
# =====================================================
@bp.route('/<int:pid>', endpoint='product_detail')
def product_detail(pid):
    product = Product.get(pid)
    if not product:
        return redirect(url_for('products.list_products'))

    # -----------------------------------------
    # 商品评价 & 统计
    # -----------------------------------------
    reviews = Feedback.get_for_product(pid)
    avg_rating, review_count = Feedback.get_product_stats(pid)

    # -----------------------------------------
    # 当前用户是否评价过该商品
    # -----------------------------------------
    my_feedback = None
    if current_user.is_authenticated:
        my_feedback = Feedback.get_user_product_feedback(current_user.id, pid)

    # -----------------------------------------
    # 卖家库存信息
    # -----------------------------------------
    sellers = Inventory.get_sellers_for_product(pid)

    # Get category name
    category_name = "Uncategorized"
    if product.category_id:
        category = Category.get(product.category_id)
        if category:
            category_name = category.name

    return render_template(
        "product_detail.html",
        product=product,
        reviews=reviews,
        avg_rating=avg_rating,
        review_count=review_count,
        my_feedback=my_feedback,
        sellers=sellers,
        category_name=category_name,
    )
