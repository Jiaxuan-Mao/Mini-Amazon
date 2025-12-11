from functools import wraps
from flask import redirect, url_for, flash
from flask_login import current_user


def seller_required(f):
    """
    Decorator to ensure only sellers can access a route.
    Redirects buyers to products page with an error message.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Please login to access this page.', 'error')
            return redirect(url_for('users.login'))
        if current_user.role != 'seller':
            flash('This page is only accessible to sellers.', 'error')
            return redirect(url_for('products.list_products'))
        return f(*args, **kwargs)
    return decorated_function


def buyer_required(f):
    """
    Decorator to ensure only buyers can access a route.
    Redirects sellers to seller dashboard with an error message.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Please login to access this page.', 'error')
            return redirect(url_for('users.login'))
        if current_user.role != 'buyer':
            flash('This page is only accessible to buyers.', 'error')
            return redirect(url_for('sellers.view_orders'))
        return f(*args, **kwargs)
    return decorated_function

