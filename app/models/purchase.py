from flask import current_app as app


class Purchase:
    def __init__(self, id, user_id, product_id, time_purchased):
        self.id = id
        self.user_id = user_id
        self.product_id = product_id
        self.time_purchased = time_purchased

    @staticmethod
    def get(id):
        rows = app.db.execute('''
SELECT id, user_id, product_id, time_purchased
FROM Purchases
WHERE id = :id
''',
                              id=id)
        return Purchase(*(rows[0])) if rows else None

    @staticmethod
    def get_all_by_uid_since(user_id, since):
        rows = app.db.execute('''
SELECT id, user_id, product_id, time_purchased
FROM Purchases
WHERE user_id = :user_id
AND time_purchased >= :since
ORDER BY time_purchased DESC
''',
                              user_id=user_id,
                              since=since)
        return [Purchase(*row) for row in rows]
