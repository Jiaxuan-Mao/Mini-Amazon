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
