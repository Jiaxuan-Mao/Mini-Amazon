from flask import render_template, redirect, url_for, flash, request, jsonify, current_app
from urllib.parse import urlparse as url_parse
from flask_login import login_user, logout_user, current_user, login_required
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, SelectField
from wtforms.validators import ValidationError, DataRequired, Email, EqualTo

from .models.user import User
from .db import DB
from flask import Blueprint

bp = Blueprint('users', __name__)


# -----------------------
# Login Form
# -----------------------
class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Sign In')


@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('products.list_products'))

    form = LoginForm()

    if form.validate_on_submit():
        user = User.get_by_auth(form.email.data, form.password.data)
        if user is None:
            flash('Invalid email or password')
            return redirect(url_for('users.login'))

        login_user(user)
        return redirect(url_for('products.list_products'))

    return render_template('login.html', title='Sign In', form=form)


# -----------------------
# Logout Route
# -----------------------
@bp.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('users.login'))


# -----------------------
# Registration Form
# -----------------------
class RegistrationForm(FlaskForm):
    firstname = StringField('First Name', validators=[DataRequired()])
    lastname  = StringField('Last Name', validators=[DataRequired()])
    email     = StringField('Email', validators=[DataRequired(), Email()])
    password  = PasswordField('Password', validators=[DataRequired()])
    password2 = PasswordField('Repeat Password', validators=[DataRequired(), EqualTo('password')])

    role = SelectField(
        'Account Type',
        choices=[('buyer', 'Buyer'), ('seller', 'Seller')],
        validators=[DataRequired()]
    )

    submit = SubmitField('Register')

    def validate_email(self, email):
        if User.email_exists(email.data):
            raise ValidationError('Already a user with this email.')


@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('products.list_products'))

    form = RegistrationForm()

    if form.validate_on_submit():
        if User.register(
            form.email.data,
            form.password.data,
            form.firstname.data,
            form.lastname.data,
            form.role.data
        ):
            flash('You are now registered!')
            return redirect(url_for('users.login'))

    return render_template('register.html', title='Register', form=form)


# ----------------------------------------------------
# ⭐️ Purchases → Now using Orders
# ----------------------------------------------------
@bp.route('/users/<int:user_id>/purchases', methods=['GET'])
@login_required
def get_user_purchases(user_id):
    """
    Show order history (uses Orders + OrderItems, not Purchases table)
    """
    if current_user.id != user_id:
        flash("You can only view your own purchases.", "error")
        return redirect(url_for("index.index"))

    from .models.order import Order, OrderItem

    orders = Order.get_all_by_buyer(user_id)

    order_summaries = []
    for order in orders:
        items = OrderItem.get_all_by_order(order.id)

        total_items = sum(i.quantity for i in items)
        is_all_fulfilled = all(i.fulfillment_status == 'fulfilled' for i in items)

        order_summaries.append({
            "order_id": order.id,
            "total_amount": float(order.total_amount),
            "item_count": total_items,
            "order_status": order.order_status,
            "time": order.created_at,
            "fulfilled": is_all_fulfilled
        })

    return render_template("purchases.html",
                           orders=order_summaries,
                           user_id=user_id)
