from flask import render_template, redirect, url_for, flash, request, jsonify, current_app
from urllib.parse import urlparse as url_parse
from flask_login import login_user, logout_user, current_user, login_required
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, RadioField
from wtforms.validators import ValidationError, DataRequired, Email, EqualTo, Optional, Length
from sqlalchemy import text

from .models.user import User
from .db import DB
from .decorators import buyer_required
from flask import Blueprint

bp = Blueprint('users', __name__)

# -----------------------
# Existing login/register
# -----------------------

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Sign In')


@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        # Already logged in → redirect based on role
        if current_user.role == 'seller':
            return redirect(url_for('sellers.view_orders'))
        else:
            return redirect(url_for('products.list_products'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.get_by_auth(form.email.data, form.password.data)
        if user is None:
            flash('Invalid email or password')
            return redirect(url_for('users.login'))
        login_user(user, remember=form.remember_me.data)
        # Auto redirect based on role
        if user.role == 'seller':
            return redirect(url_for('sellers.view_orders'))
        else:
            next_page = request.args.get('next')
            if not next_page or url_parse(next_page).netloc != '':
                next_page = url_for('products.list_products')
            return redirect(next_page)
    return render_template('login.html', title='Sign In', form=form)


class RegistrationForm(FlaskForm):
    firstname = StringField('First Name', validators=[DataRequired()])
    lastname = StringField('Last Name', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    password2 = PasswordField(
        'Repeat Password',
        validators=[DataRequired(), EqualTo('password')]
    )
    role = RadioField(
        'Register as:',
        choices=[('buyer', 'Buyer'), ('seller', 'Seller')],
        default='buyer',
        validators=[DataRequired()]
    )
    address = StringField('Address', validators=[Optional(), Length(max=255)])
    submit = SubmitField('Register')

    def validate_email(self, email):
        if User.email_exists(email.data):
            raise ValidationError('Already a user with this email.')


@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        # Already logged in → redirect based on role
        if current_user.role == 'seller':
            return redirect(url_for('sellers.view_orders'))
        else:
            return redirect(url_for('products.list_products'))
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User.register(
            form.email.data,
            form.password.data,
            form.firstname.data,
            form.lastname.data,
            form.role.data,
            form.address.data
        )
        if user:
            flash('Congratulations, you are now a registered user!')
            return redirect(url_for('users.login'))
    return render_template('register.html', title='Register', form=form)


@bp.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('index.index'))


# -----------------------
# Profile / Account
# -----------------------

class ProfileForm(FlaskForm):
    firstname = StringField('First Name', validators=[DataRequired()])
    lastname = StringField('Last Name', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    address = StringField('Address', validators=[Optional(), Length(max=255)])
    submit = SubmitField('Save changes')

    def validate_email(self, email):
        # Only check for duplicate if email is being changed
        if current_user.is_authenticated and email.data == current_user.email:
            return
        if User.email_exists(email.data):
            raise ValidationError('Already a user with this email.')


@bp.route('/account', methods=['GET', 'POST'])
@login_required
def account():
    form = ProfileForm()
    if request.method == 'GET':
        # Pre-fill form
        form.firstname.data = current_user.firstname
        form.lastname.data = current_user.lastname
        form.email.data = current_user.email
        form.address.data = current_user.address
    elif form.validate_on_submit():
        updated = User.update_profile(
            current_user.id,
            form.firstname.data,
            form.lastname.data,
            form.email.data,
            form.address.data
        )
        if updated:
            flash('Profile updated successfully.')
            # Refresh current logged-in user info
            login_user(updated)
            return redirect(url_for('users.account'))
        else:
            flash('Failed to update profile.')
    return render_template(
        'account.html',
        title='My Account',
        form=form
    )


@bp.route('/my/purchases')
@login_required
@buyer_required
def my_purchases():
    rows = User.get_purchases(current_user.id)
    return render_template(
        'user_purchases.html',
        title='My Purchases',
        purchases=rows,
        user=current_user
    )


@bp.route('/users/<int:user_id>')
def user_public(user_id):
    """Simple public view: show name, email, address."""
    user = User.get(user_id)
    if not user:
        return render_template('user_public.html', user=None), 404
    return render_template('user_public.html', user=user)


# ---------------------------------------------
# Milestone 3:  /api/users/<user_id>/purchases
# Enhanced version (improved schema + display)
# ---------------------------------------------

@bp.route('/api/users/<int:user_id>/purchases', methods=['GET'])
def get_user_purchases(user_id):
    """
    Return all purchases of the given user in JSON format.
    Enhanced version: includes product details, purchase time,
    product links, and user name.
    """
    try:
        db = DB(current_app)
        engine = db.engine

        with engine.connect() as conn:
            query = text("""
                SELECT 
                    p.id AS purchase_id,
                    p.user_id,
                    u.firstname || ' ' || u.lastname AS user_name,
                    pr.id AS product_id,
                    pr.name AS product_name,
                    pr.price AS product_price,
                    p.time_purchased AS purchase_time
                FROM Purchases p
                LEFT JOIN Products pr ON p.product_id = pr.id
                LEFT JOIN Users u ON p.user_id = u.id
                WHERE p.user_id = :uid
                ORDER BY p.time_purchased DESC;
            """)
            rows = conn.execute(query, {"uid": user_id}).mappings().all()

        purchases = []
        for r in rows:
            purchases.append({
                "purchase_id": r["purchase_id"],
                "product_id": r["product_id"],
                "product_name": r["product_name"],
                "product_price": float(r["product_price"]) if r["product_price"] else 0.0,
                "purchase_time": r["purchase_time"].isoformat() if r["purchase_time"] else None
            })

        result = {
            "user_id": user_id,
            "user_name": rows[0]["user_name"] if rows else f"User {user_id}",
            "purchase_count": len(purchases),
            "purchases": purchases
        }

        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500
