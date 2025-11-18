from flask_login import UserMixin
from flask import current_app as app
from werkzeug.security import generate_password_hash, check_password_hash
from .. import login


class User(UserMixin):
    def __init__(self, id, email, firstname, lastname):
        # Always store user ID as integer
        try:
            self.id = int(id)
        except (TypeError, ValueError):
            self.id = None

        self.email = email
        self.firstname = firstname
        self.lastname = lastname

    # -------------------------------
    # Authentication helpers
    # -------------------------------
    @staticmethod
    def get_by_auth(email, password):
        rows = app.db.execute("""
            SELECT password, id, email, firstname, lastname
            FROM Users
            WHERE email = :email
        """, email=email)

        if not rows:
            return None  # email not found

        hashed_pw, id, email, firstname, lastname = rows[0]
        if not check_password_hash(hashed_pw, password):
            return None  # wrong password

        return User(id, email, firstname, lastname)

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
    def register(email, password, firstname, lastname):
        try:
            rows = app.db.execute("""
                INSERT INTO Users(email, password, firstname, lastname)
                VALUES(:email, :password, :firstname, :lastname)
                RETURNING id
            """,
            email=email,
            password=generate_password_hash(password),
            firstname=firstname,
            lastname=lastname)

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
            SELECT id, email, firstname, lastname
            FROM Users
            WHERE id = :id
        """, id=uid)

        return User(*(rows[0])) if rows else None
