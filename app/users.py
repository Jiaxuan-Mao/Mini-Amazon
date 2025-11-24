from flask import render_template, redirect, url_for, flash, request, jsonify, current_app
from urllib.parse import urlparse as url_parse
from flask_login import login_user, logout_user, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, SelectField
from wtforms.validators import ValidationError, DataRequired, Email, EqualTo
from sqlalchemy import text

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

    # 🔥 Buyer / Seller choice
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
# ⭐️ Missing API — Restore /api/users/<id>/purchases
# ----------------------------------------------------
@bp.route('/api/users/<int:user_id>/purchases', methods=['GET'])
def get_user_purchases(user_id):
    """
    Used by multiple templates in your project.
    Restored to avoid BuildError.
    """
    try:
        db = DB(current_app)
        engine = db.engine

        with engine.connect() as conn:
            query = text("""
                SELECT 
                    p.id AS purchase_id,
                    p.uid AS user_id,
                    pr.id AS product_id,
                    pr.name AS product_name,
                    pr.price AS product_price,
                    p.time_purchased
                FROM Purchases p
                LEFT JOIN Products pr ON p.pid = pr.id
                WHERE p.uid = :uid
                ORDER BY p.time_purchased DESC;
            """)
            rows = conn.execute(query, {"uid": user_id}).mappings().all()

        purchases = []
        for r in rows:
            purchases.append({
                "purchase_id": r["purchase_id"],
                "user_id": r["user_id"],
                "product_id": r["product_id"],
                "product_name": r["product_name"],
                "product_price": float(r["product_price"]),
                "time_purchased": r["time_purchased"]
            })

        return jsonify(purchases)

    except Exception as e:
        return jsonify({"error": str(e)}), 500
