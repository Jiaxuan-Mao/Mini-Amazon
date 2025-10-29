from flask import render_template, redirect, url_for, flash, request, jsonify, current_app
from urllib.parse import urlparse as url_parse
from flask_login import login_user, logout_user, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField
from wtforms.validators import ValidationError, DataRequired, Email, EqualTo
from sqlalchemy import text

from .models.user import User
from .db import DB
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
        return redirect(url_for('index.index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.get_by_auth(form.email.data, form.password.data)
        if user is None:
            flash('Invalid email or password')
            return redirect(url_for('users.login'))
        login_user(user)
        next_page = request.args.get('next')
        if not next_page or url_parse(next_page).netloc != '':
            next_page = url_for('index.index')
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
    submit = SubmitField('Register')

    def validate_email(self, email):
        if User.email_exists(email.data):
            raise ValidationError('Already a user with this email.')


@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index.index'))
    form = RegistrationForm()
    if form.validate_on_submit():
        if User.register(
            form.email.data,
            form.password.data,
            form.firstname.data,
            form.lastname.data
        ):
            flash('Congratulations, you are now a registered user!')
            return redirect(url_for('users.login'))
    return render_template('register.html', title='Register', form=form)


@bp.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('index.index'))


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
                    p.total AS total_amount,
                    COALESCE(p.quantity, 1) AS quantity,
                    COALESCE(p.created_at, datetime('now')) AS purchase_time
                FROM Purchases p
                LEFT JOIN Products pr ON p.product_id = pr.id
                LEFT JOIN Users u ON p.user_id = u.id
                WHERE p.user_id = :uid
                ORDER BY p.created_at DESC;
            """)
            rows = conn.execute(query, {"uid": user_id}).mappings().all()

        purchases = []
        for r in rows:
            purchases.append({
                "purchase_id": r["purchase_id"],
                "product_id": r["product_id"],
                "product_name": r["product_name"],
                "product_price": r["product_price"],
                "quantity": r["quantity"],
                "total_amount": r["total_amount"],
                "purchase_time": r["purchase_time"],
                "product_link": f"/api/products/{r['product_id']}"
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
