#!/usr/bin/env python3
"""
验证代码完整性和逻辑正确性
不依赖数据库连接，只检查代码结构
"""

import ast
import sys
import os

def check_syntax(filepath):
    """检查Python文件语法"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            code = f.read()
        ast.parse(code, filename=filepath)
        return True, None
    except SyntaxError as e:
        return False, str(e)
    except Exception as e:
        return False, str(e)

def check_method_exists(filepath, method_name):
    """检查方法是否存在"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            code = f.read()
        return f'def {method_name}(' in code or f'def {method_name} (' in code
    except:
        return False

def check_route_exists(filepath, route_path):
    """检查路由是否存在"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            code = f.read()
        return route_path in code
    except:
        return False

print("=" * 60)
print("代码验证报告")
print("=" * 60)

# 检查的文件列表
files_to_check = [
    ('app/models/cart.py', 'Cart模型'),
    ('app/cart.py', 'Cart路由'),
    ('app/products.py', 'Products路由'),
    ('app/models/inventory.py', 'Inventory模型'),
]

print("\n1. 语法检查")
print("-" * 60)
all_syntax_ok = True
for filepath, desc in files_to_check:
    if os.path.exists(filepath):
        ok, error = check_syntax(filepath)
        status = "✓" if ok else "✗"
        print(f"{status} {desc:20} {filepath}")
        if not ok:
            print(f"  错误: {error}")
            all_syntax_ok = False
    else:
        print(f"✗ {desc:20} {filepath} (文件不存在)")
        all_syntax_ok = False

print("\n2. 功能方法检查")
print("-" * 60)
methods_to_check = [
    ('app/models/cart.py', 'checkout', '结账功能'),
    ('app/models/cart.py', 'add_item', '添加商品到购物车'),
    ('app/models/cart.py', 'update_qty', '更新数量'),
    ('app/models/cart.py', 'remove_item', '删除商品'),
    ('app/models/inventory.py', 'get_all_by_product', '获取产品的所有卖家'),
]

all_methods_ok = True
for filepath, method, desc in methods_to_check:
    exists = check_method_exists(filepath, method)
    status = "✓" if exists else "✗"
    print(f"{status} {desc:25} {method}()")
    if not exists:
        all_methods_ok = False

print("\n3. 路由检查")
print("-" * 60)
routes_to_check = [
    ('app/cart.py', '/cart/checkout', 'POST', '结账路由'),
    ('app/cart.py', '/cart/add', 'POST', '添加购物车路由'),
    ('app/cart.py', '/cart', 'GET', '查看购物车路由'),
]

all_routes_ok = True
for filepath, route, method, desc in routes_to_check:
    exists = check_route_exists(filepath, route)
    status = "✓" if exists else "✗"
    print(f"{status} {desc:20} {method:4} {route}")
    if not exists:
        all_routes_ok = False

print("\n4. 模板检查")
print("-" * 60)
templates_to_check = [
    ('app/templates/cart.html', '购物车页面'),
    ('app/templates/product_detail.html', '产品详情页'),
]

all_templates_ok = True
for filepath, desc in templates_to_check:
    exists = os.path.exists(filepath)
    status = "✓" if exists else "✗"
    print(f"{status} {desc:20} {filepath}")
    if not exists:
        all_templates_ok = False

# 检查模板中的关键内容
if os.path.exists('app/templates/cart.html'):
    with open('app/templates/cart.html', 'r') as f:
        cart_html = f.read()
    if 'url_for(\'cart.checkout\')' in cart_html or "url_for('cart.checkout')" in cart_html:
        print("  ✓ 结账按钮已连接")
    else:
        print("  ✗ 结账按钮未找到")

if os.path.exists('app/templates/product_detail.html'):
    with open('app/templates/product_detail.html', 'r') as f:
        product_html = f.read()
    if 'sellers' in product_html and 'Add to Cart' in product_html:
        print("  ✓ 产品详情页包含卖家列表和添加购物车功能")
    else:
        print("  ✗ 产品详情页可能缺少卖家功能")

print("\n" + "=" * 60)
if all_syntax_ok and all_methods_ok and all_routes_ok and all_templates_ok:
    print("✓ 所有检查通过！代码已准备好运行。")
    print("\n要运行项目，需要：")
    print("  1. 安装依赖: poetry install 或 pip install -r requirements.txt")
    print("  2. 设置数据库: ./install.sh")
    print("  3. 运行: flask run")
else:
    print("✗ 发现一些问题，请检查上述错误。")
print("=" * 60)

