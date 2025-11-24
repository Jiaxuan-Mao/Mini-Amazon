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
# ⭐️ Purchases Page
# ----------------------------------------------------
@bp.route('/users/<int:user_id>/purchases', methods=['GET'])
@login_required
def get_user_purchases(user_id):
    """
    Display purchase history page for a user.
    """
    # Only allow users to view their own purchases
    if current_user.id != user_id:
        flash("You can only view your own purchases.", "error")
        return redirect(url_for("index.index"))
    
    try:
        from .db import DB
        db = DB(current_app)
        
        rows = db.execute("""
            SELECT 
                p.id,
                p.user_id,
                pr.id,
                pr.name,
                pr.price,
                p.time_purchased
            FROM Purchases p
            LEFT JOIN Products pr ON p.pid = pr.id
            WHERE p.user_id = :uid
            ORDER BY p.time_purchased DESC
        """, uid=user_id)

        purchases = []
        for row in rows:
            purchases.append({
                "purchase_id": row[0],
                "user_id": row[1],
                "product_id": row[2] if row[2] else None,
                "product_name": row[3] if row[3] else None,
                "product_price": float(row[4]) if row[4] else None,
                "time_purchased": row[5] if row[5] else None
            })

        return render_template('purchases.html', purchases=purchases, user_id=user_id)

    except Exception as e:
        import traceback
        print(f"Error in get_user_purchases: {str(e)}")
        print(traceback.format_exc())
        flash("Error loading purchase history.", "error")
        return redirect(url_for("index.index"))

# ----------------------------------------------------
# ⭐️ Purchases API (for backward compatibility)
# ----------------------------------------------------
@bp.route('/api/users/<int:user_id>/purchases', methods=['GET'])
def get_user_purchases_api(user_id):
    """
    API endpoint for purchase history (returns JSON).
    """
    try:
        from .db import DB
        db = DB(current_app)
        
        rows = db.execute("""
            SELECT 
                p.id,
                p.user_id,
                pr.id,
                pr.name,
                pr.price,
                p.time_purchased
            FROM Purchases p
            LEFT JOIN Products pr ON p.pid = pr.id
            WHERE p.user_id = :uid
            ORDER BY p.time_purchased DESC
        """, uid=user_id)

        purchases = []
        for row in rows:
            purchases.append({
                "purchase_id": row[0],
                "user_id": row[1],
                "product_id": row[2] if row[2] else None,
                "product_name": row[3] if row[3] else None,
                "product_price": float(row[4]) if row[4] else None,
                "time_purchased": row[5].isoformat() if row[5] else None
            })

        return jsonify(purchases)

    except Exception as e:
        import traceback
        print(f"Error in get_user_purchases_api: {str(e)}")
        print(traceback.format_exc())
        return jsonify([])
