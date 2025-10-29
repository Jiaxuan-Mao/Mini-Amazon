# app/products.py
from flask import Blueprint, render_template, request, redirect, url_for
from app.models.product import Product

bp = Blueprint('products', __name__, url_prefix='/products')

# 统一入口：/products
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

    # ⚠️ 注意这里：模板名是 topk_products.html（因为你没有 products/ 文件夹）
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
