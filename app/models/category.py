from flask import current_app as app

class Category:
    def __init__(self, id, name):
        self.id = id
        self.name = name

    # =====================================
    # Get category by ID
    # =====================================
    @staticmethod
    def get_by_id(cid):
        rows = app.db.execute("""
            SELECT id, name
            FROM Categories
            WHERE id = :cid
        """, cid=cid)

        return Category(*rows[0]) if rows else None

    # =====================================
    # Get ALL categories
    # =====================================
    @staticmethod
    def get_all():
        rows = app.db.execute("""
            SELECT id, name
            FROM Categories
            ORDER BY name ASC
        """)

        return [Category(*row) for row in rows]

    # =====================================
    # Optional: Get category by name
    # =====================================
    @staticmethod
    def get_by_name(name):
        rows = app.db.execute("""
            SELECT id, name
            FROM Categories
            WHERE name = :name
        """, name=name)

        return Category(*rows[0]) if rows else None
