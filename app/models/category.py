from flask import current_app as app

class Category:
    @staticmethod
    def get_all():
        rows = app.db.execute('''
SELECT id, name
FROM Categories
ORDER BY name
        ''')
        return rows

    @staticmethod
    def get(id):
        rows = app.db.execute('''
SELECT id, name
FROM Categories
WHERE id = :id
        ''', id=id)
        return rows[0] if rows else None
