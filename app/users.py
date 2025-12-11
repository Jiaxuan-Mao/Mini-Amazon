from flask import (
    render_template, redirect, url_for, flash,
    request, jsonify, current_app
)
from urllib.parse import urlparse as url_parse
from flask_login import (
    login_user, logout_user,
    current_user, login_required
)
from flask_wtf import FlaskForm
from wtforms import (
    StringField, PasswordField, BooleanField,
    SubmitField, SelectField
)
from wtforms.validators import (
    ValidationError, DataRequired, Email,
    EqualTo, Optional
)

from .models.user import User
from flask import Blueprint

bp = Blueprint('users', __name__)


# ======================================================
# LOGIN
# ======================================================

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
            flash("Invalid email or password")
            return redirect(url_for('users.login'))

        login_user(user)
        return redirect(url_for('products.list_products'))

    return render_template("login.html", title="Sign In", form=form)


# ======================================================
# LOGOUT
# ======================================================

@bp.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('users.login'))


# ======================================================
# REGISTRATION
# ======================================================

class RegistrationForm(FlaskForm):
    firstname = StringField('First Name', validators=[DataRequired()])
    lastname = StringField('Last Name', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    password2 = PasswordField(
        'Repeat Password',
        validators=[DataRequired(), EqualTo('password')]
    )

    role = SelectField(
        'Account Type',
        choices=[('buyer', 'Buyer'), ('seller', 'Seller')],
        validators=[DataRequired()]
    )

    submit = SubmitField('Register')

    def validate_email(self, email):
        if User.email_exists(email.data):
            raise ValidationError("Already a user with this email.")


@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('products.list_products'))

    form = RegistrationForm()

    if form.validate_on_submit():
        user = User.register(
            form.email.data,
            form.password.data,
            form.firstname.data,
            form.lastname.data,
            form.role.data
        ):
            flash("Registration successful!")
            return redirect(url_for('users.login'))

    return render_template("register.html", form=form)


# ======================================================
# PURCHASE HISTORY + SEARCH + CHART API
# ======================================================

@bp.route('/users/<int:user_id>/purchases')
@login_required
def get_user_purchases(user_id):
    if current_user.id != user_id:
        flash("You can only view your own purchases.")
        return redirect(url_for("index.index"))

    from .models.order import Order, OrderItem

    keyword = request.args.get("k", "").strip().lower()

    orders = Order.get_all_by_buyer(user_id)

    summaries = []

    for order in orders:
        items = OrderItem.get_all_by_order(order.id)

        # Search filter
        if keyword:
            match = any(keyword in i.product_name.lower() for i in items)
            if not match:
                continue

        summaries.append({
            "order_id": order.id,
            "total_amount": float(order.total_amount),
            "item_count": sum(i.quantity for i in items),
            "order_status": order.order_status,
            "time": order.created_at.strftime("%Y-%m-%d"),
            "fulfilled": all(i.fulfillment_status == 'fulfilled' for i in items)
        })

    return render_template(
        "purchases.html",
        orders=summaries,
        keyword=keyword,
        user_id=user_id
    )


@bp.route('/users/<int:user_id>/purchases/chart-data')
@login_required
def purchases_chart_data(user_id):
    if current_user.id != user_id:
        return jsonify({"error": "unauthorized"}), 403

    from .models.order import Order

    orders = Order.get_all_by_buyer(user_id)

    monthly = {}

    for o in orders:
        month = o.created_at.strftime("%Y-%m")
        monthly[month] = monthly.get(month, 0) + float(o.total_amount)

    labels = sorted(monthly.keys())
    values = [monthly[m] for m in labels]

    return jsonify({"labels": labels, "values": values})


# ======================================================
# ACCOUNT PAGE
# ======================================================

@bp.route('/account')
@login_required
def account():
    return render_template("account.html", user=current_user)


# ======================================================
# EDIT ACCOUNT
# ======================================================

class EditProfileForm(FlaskForm):
    firstname = StringField('First Name', validators=[DataRequired()])
    lastname = StringField('Last Name', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    address = StringField('Address')
    password = PasswordField(
        'New Password (Leave blank to keep current)',
        validators=[Optional()]
    )
    submit = SubmitField('Save Changes')


@bp.route('/account/edit', methods=['GET', 'POST'])
@login_required
def edit_account():
    form = EditProfileForm()

    if request.method == 'GET':
        form.firstname.data = current_user.firstname
        form.lastname.data = current_user.lastname
        form.email.data = current_user.email
        form.address.data = current_user.address

    if form.validate_on_submit():

        # email is taken?
        if form.email.data != current_user.email and User.email_exists(form.email.data):
            flash("Email already used by another account.")
            return render_template("edit_account.html", form=form)

        try:
            # update main fields
            current_app.db.execute("""
                UPDATE Users
                SET firstname=:fn, lastname=:ln, email=:email, address=:addr
                WHERE id=:uid
            """, fn=form.firstname.data,
                 ln=form.lastname.data,
                 email=form.email.data,
                 addr=form.address.data,
                 uid=current_user.id)

            # update password if provided
            if form.password.data:
                from werkzeug.security import generate_password_hash
                current_app.db.execute("""
                    UPDATE Users SET password=:pw WHERE id=:uid
                """, pw=generate_password_hash(form.password.data),
                     uid=current_user.id)

            flash("Profile updated!")
            return redirect(url_for("users.account"))

        except Exception as e:
            flash("Database error: " + str(e))

    return render_template("edit_account.html", form=form)


# ======================================================
# WALLET
# ======================================================

@bp.route('/wallet')
@login_required
def wallet():
    row = current_app.db.execute("""
        SELECT balance FROM Users WHERE id = :uid
    """, uid=current_user.id)

    balance = float(row[0][0]) if row else 0

    return render_template("wallet.html", balance=balance)


# Deposit (GET + POST)
@bp.route('/wallet/deposit', methods=['GET', 'POST'])
@login_required
def wallet_deposit():
    if request.method == 'POST':
        amount = float(request.form.get("amount", 0))
        if amount <= 0:
            flash("Invalid deposit amount.")
            return redirect(url_for('users.wallet_deposit'))

        current_app.db.execute("""
            UPDATE Users SET balance = balance + :amt WHERE id = :uid
        """, amt=amount, uid=current_user.id)

        flash(f"Deposited ${amount:.2f}!")
        return redirect(url_for('users.wallet'))

    return render_template("wallet_deposit.html")


# Withdraw (GET + POST)
@bp.route('/wallet/withdraw', methods=['GET', 'POST'])
@login_required
def wallet_withdraw():
    if request.method == 'POST':
        amount = float(request.form.get("amount", 0))

        row = current_app.db.execute("""
            SELECT balance FROM Users WHERE id=:uid
        """, uid=current_user.id)
        balance = float(row[0][0])

        if amount <= 0 or amount > balance:
            flash("Invalid withdrawal amount.")
            return redirect(url_for('users.wallet_withdraw'))

        current_app.db.execute("""
            UPDATE Users SET balance = balance - :amt WHERE id = :uid
        """, amt=amount, uid=current_user.id)

        flash(f"Withdrew ${amount:.2f}!")
        return redirect(url_for('users.wallet'))

    return render_template("wallet_withdraw.html")
