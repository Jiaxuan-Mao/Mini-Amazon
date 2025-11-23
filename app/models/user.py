from flask_login import UserMixin
from flask import current_app as app
from werkzeug.security import generate_password_hash, check_password_hash
from .. import login


class User(UserMixin):
    def __init__(self, id, email, firstname, lastname, role, balance=0, address=None):
        # Always store user ID as integer
        try:
            self.id = int(id)
        except (TypeError, ValueError):
            self.id = None

        self.email = email
        self.firstname = firstname
        self.lastname = lastname
        self.role = role  # 'buyer' or 'seller'
        self.balance = float(balance) if balance is not None else 0.0
        self.address = address

    # -------------------------------
    # Authentication helpers
    # -------------------------------
    @staticmethod
    def get_by_auth(email, password):
        rows = app.db.execute("""
            SELECT password, id, email, firstname, lastname, role, balance, address
            FROM Users
            WHERE email = :email
        """, email=email)

        if not rows:
            return None  # email not found

        hashed_pw, id, email, firstname, lastname, role, balance, address = rows[0]
        if not check_password_hash(hashed_pw, password):
            return None  # wrong password

        return User(id, email, firstname, lastname, role, balance, address)

    @staticmethod
    def email_exists(email):
        rows = app.db.execute("""
            SELECT 1 FROM Users WHERE email = :email
        """, email=email)
        return len(rows) > 0

    # -------------------------------
    # Register new user
    # -------------------------------
    @staticmethod
    def register(email, password, firstname, lastname, role, address=None):
        try:
            rows = app.db.execute("""
                INSERT INTO Users(email, password, firstname, lastname, role, address)
                VALUES(:email, :password, :firstname, :lastname, :role, :address)
                RETURNING id
            """,
            email=email,
            password=generate_password_hash(password),
            firstname=firstname,
            lastname=lastname,
            role=role,
            address=address)

            uid = int(rows[0][0])
            return User.get(uid)

        except Exception as e:
            print(f"[User.register] Error: {e}")
            return None

    # -------------------------------
    # Flask-Login integration
    # -------------------------------
    @staticmethod
    @login.user_loader
    def get(user_id):
        """Load a user for Flask-Login. Flask passes user_id as str, so convert to int."""
        try:
            uid = int(user_id)
        except (TypeError, ValueError):
            return None

        rows = app.db.execute("""
            SELECT id, email, firstname, lastname, role, balance, address
            FROM Users
            WHERE id = :id
        """, id=uid)

        return User(*(rows[0])) if rows else None

    # -------------------------------
    # Profile helpers
    # -------------------------------
    @staticmethod
    def update_profile(user_id, firstname, lastname, email, address):
        """Update basic profile fields and return a fresh User object."""
        rows = app.db.execute("""
            UPDATE Users
            SET firstname = :firstname,
                lastname  = :lastname,
                email     = :email,
                address   = :address
            WHERE id = :uid
            RETURNING id, email, firstname, lastname, role, balance, address
        """,
        uid=user_id,
        firstname=firstname,
        lastname=lastname,
        email=email,
        address=address)
        return User(*(rows[0])) if rows else None

    @staticmethod
    def change_password(user_id, old_password, new_password):
        """Change password if old_password matches; return True/False."""
        rows = app.db.execute("""
            SELECT password
            FROM Users
            WHERE id = :uid
        """, uid=user_id)
        if not rows:
            return False
        hashed_pw = rows[0][0]
        if not check_password_hash(hashed_pw, old_password):
            return False
        app.db.execute("""
            UPDATE Users
            SET password = :pw
            WHERE id = :uid
        """, uid=user_id, pw=generate_password_hash(new_password))
        return True

    # -------------------------------
    # Balance helpers
    # -------------------------------
    def get_balance(self):
        return self.balance

    @staticmethod
    def adjust_balance(user_id, delta):
        """Add delta (can be negative) to user's balance and return updated User."""
        rows = app.db.execute("""
            UPDATE Users
            SET balance = balance + :delta
            WHERE id = :uid
            RETURNING id, email, firstname, lastname, role, balance, address
        """,
        uid=user_id,
        delta=delta)
        return User(*(rows[0])) if rows else None

    # -------------------------------
    # Seller/Buyer distinction
    # -------------------------------
    @staticmethod
    def is_seller(user_id):
        """Check if user is a seller (has inventory items)."""
        rows = app.db.execute("""
            SELECT 1 FROM Inventory WHERE seller_id = :uid LIMIT 1
        """, uid=user_id)
        return len(rows) > 0

    @staticmethod
    def is_buyer(user_id):
        """Check if user is a buyer (has purchases or cart items)."""
        rows = app.db.execute("""
            SELECT 1 FROM Purchases WHERE user_id = :uid
            UNION
            SELECT 1 FROM Carts WHERE buyer_id = :uid
            LIMIT 1
        """, uid=user_id)
        return len(rows) > 0

    # -------------------------------
    # Purchases helper
    # -------------------------------
    @staticmethod
    def get_purchases(user_id):
        """Return list of purchases (joined with Products) for templates."""
        rows = app.db.execute("""
            SELECT
                p.id              AS id,
                p.time_purchased  AS time_purchased,
                pr.id             AS product_id,
                pr.name           AS product_name,
                pr.price          AS product_price
            FROM Purchases p
            JOIN Products pr
              ON p.product_id = pr.id
            WHERE p.user_id = :uid
            ORDER BY p.time_purchased DESC
        """, uid=user_id)
        return rows
