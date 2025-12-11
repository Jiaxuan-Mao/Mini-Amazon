from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import current_user

from app.models.product import Product
from app.models.feedback import Feedback
from app.models.category import Category
from app.models.inventory import Inventory

bp = Blueprint('products', __name__, url_prefix='/products')


# =====================================================
# 1. 产品列表页：搜索 + 分类 + 排序 + 过滤 + Top-K
# =====================================================
@bp.route('/', endpoint='list_products')
def list_products():

    # ---------- 参数获取 ----------
    keyword = request.args.get('q', default='', type=str)
    category_id = request.args.get('category', type=int)
    sort = request.args.get('sort', default='', type=str)

    # NEW filters
    min_rating = request.args.get('min_rating', type=float)
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)

    k = request.args.get('k', type=int)

    # ---------- 搜索 / 分类 / 排序 / 过滤 ----------
    products = Product.search(
        query=keyword,
        category_id=category_id,
        sort=sort,
        min_rating=min_rating,
        min_price=min_price,
        max_price=max_price,
    )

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

    categories = Category.get_all()

    return render_template(
        "products.html",
        products=products,
        categories=categories,

        # 保留旧参数
        keyword=keyword,
        category_id=category_id,
        sort=sort,

        # 传入新参数到模板
        min_rating=min_rating,
        min_price=min_price,
        max_price=max_price,

        top_products=top_products,
        top_note=top_note,
        k=k or "",
    )


# =====================================================
# 2. 产品详情页：产品信息 + seller列表 + 评价
# =====================================================
@bp.route('/<int:pid>', endpoint='product_detail')
def product_detail(pid):

    # ---------- 产品 ----------
    product = Product.get(pid)
    if not product:
        flash("Product not found.", "warning")
        return redirect(url_for('products.list_products'))

    # ---------- 卖家列表 ----------
    sellers = Inventory.get_sellers_for_product(pid)
    if not sellers:
        flash("This product is currently unavailable.", "warning")
        return redirect(url_for('products.list_products'))

    # ---------- 评论 ----------
    reviews = Feedback.get_for_product(pid)
    avg_rating, review_count = Feedback.get_product_stats(pid)

    # ---------- 类别 ----------
    category = Category.get_by_id(product.category_id) if product.category_id else None
    category_name = category.name if category else "Uncategorized"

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
        sellers=sellers,
        category_name=category_name,
    )
