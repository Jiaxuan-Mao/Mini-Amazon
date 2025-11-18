from flask import current_app as app

class Product:
    def __init__(self, id, name, price, available):
        self.id = id
        self.name = name
        self.price = price
        self.available = available

    @staticmethod
    def get(id):
        rows = app.db.execute('''
SELECT id, name, price, available
FROM Products
WHERE id = :id
''',
                              id=id)
        return Product(*rows[0]) if rows is not None and len(rows) > 0 else None

    @staticmethod
    def get_all(available=True):
        rows = app.db.execute('''
SELECT id, name, price, available
FROM Products
WHERE available = :available
''',
                              available=available)
        return [Product(*row) for row in rows] if rows is not None else []

    @staticmethod
    def get_top_k(k):

        try:
            k = int(k)
        except (TypeError, ValueError):
            k = 5
        if k < 1:
            k = 5

        if k > 100:
            k = 100

        rows = app.db.execute('''
SELECT id, name, price, available
FROM Products
WHERE available = TRUE
ORDER BY price DESC
LIMIT :k
''',
                              k=k)
        return [Product(*row) for row in rows] if rows is not None else []
        