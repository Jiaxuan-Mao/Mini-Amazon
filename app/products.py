# app/products.py
from flask import Blueprint, render_template, request, redirect, url_for
from flask_login import current_user

from app.models.product import Product
from app.models.feedback import Feedback
from app.models.inventory import Inventory

bp = Blueprint('products', __name__, url_prefix='/products')


# =========================
# 1. /products  产品列表 + Top-K
# =========================
@bp.route('/', endpoint='list_products')
def list_products():
    """
    /products           -> 显示全部产品
    /products?k=10      -> 页面顶部多一个 Top 10 区块 + 下方仍是全部产品
    """
    k = request.args.get('k', type=int)

    all_products = Product.get_all(available=True)
    top_products = None
    top_note = None
    if k and k > 0:
        if k > 100:
            k = 100
        top_products = Product.get_top_k(k)
        top_note = f"Top {k} Most Expensive Products"

    return render_template(
        'topk_products.html',
        all_products=all_products,
        top_products=top_products,
        top_note=top_note,
        k=k or ''
    )


# 兼容旧路由：/products/topk?k=10
@bp.route('/topk', endpoint='topk_products')
def topk_products():
    k = request.args.get('k', default=5, type=int)
    if k is None or k < 1:
        k = 5
    if k > 100:
        k = 100
    return redirect(url_for('products.list_products', k=k), code=302)


# =========================
# 2. /products/<pid>  单个产品详情 + Reviews
# =========================
@bp.route('/<int:pid>', endpoint='product_detail')
def product_detail(pid):
    """
    /products/<pid>  显示单个产品详情，并附带评价信息
    """
    # 1. 产品基本信息
    product = Product.get(pid)
    if not product:
        # 如果产品不存在，就回到产品列表
        return redirect(url_for('products.list_products'))

    # 2. 这个产品的所有评价
    reviews = Feedback.get_for_product(pid)

    # 3. 这个产品的平均分和评价数量
    avg_rating, review_count = Feedback.get_product_stats(pid)

    # 4. 当前用户对这个产品的评价（如果登录）
    my_feedback = None
    if current_user.is_authenticated:
        my_feedback = Feedback.get_user_product_feedback(current_user.id, pid)

    # 5. 获取所有销售此产品的卖家及其库存信息
    sellers = Inventory.get_all_by_product(pid)

    # 6. 渲染详情页
    return render_template(
        'product_detail.html',
        product=product,
        reviews=reviews,
        avg_rating=avg_rating,
        review_count=review_count,
        my_feedback=my_feedback,
        sellers=sellers,
    )
