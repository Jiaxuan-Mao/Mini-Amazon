from flask import Blueprint, render_template, request, redirect, url_for, flash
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

    # ---------- 搜索 / 分类 / 排序 ----------
    if keyword or category_id or sort:
        products = Product.search(
            query=keyword,
            category_id=category_id,
            sort=sort
        )
    else:
        products = Product.get_all(available=True)

    # ---------- 过滤掉没有卖家的商品 ----------
    products = [p for p in products if Inventory.has_seller(p.id)]

    # ---------- Top-K ----------
    top_products = None
    top_note = None
    if k and k > 0:
        k = min(k, 100)
        top_products = Product.get_top_k(k)
        top_products = [p for p in top_products if Inventory.has_seller(p.id)]
        top_note = f"Top {k} Most Expensive Products"

    # 所有类别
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
# 2. 产品详情页：信息 + sellers + 完全只读 reviews
# =====================================================
@bp.route('/<int:pid>', endpoint='product_detail')
def product_detail(pid):
    # ---------- 产品 ----------
    product = Product.get(pid)
    if not product:
        flash("Product not found.", "warning")
        return redirect(url_for('products.list_products'))

    # ---------- 卖家 ----------
    sellers = Inventory.get_sellers_for_product(pid)

    if not sellers:
        flash("This product is currently unavailable.", "warning")
        return redirect(url_for('products.list_products'))

    # ---------- 评论（全部只读） ----------
    reviews = Feedback.get_for_product(pid)
    avg_rating, review_count = Feedback.get_product_stats(pid)

    # ---------- 获取类别名 ----------
    category = Category.get_by_id(product.category_id) if product.category_id else None
    category_name = category.name if category else "Uncategorized"

    # ---------- 不再允许在 product detail 写评论 ----------
    # 所以不传 my_feedback，也不显示写评论控件

    return render_template(
        "product_detail.html",
        product=product,
        reviews=reviews,
        avg_rating=avg_rating,
        review_count=review_count,
        sellers=sellers,
        category_name=category_name
    )
