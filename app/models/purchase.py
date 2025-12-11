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
            SELECT id, uid, pid, time_purchased
            FROM Purchases
            WHERE id = :id
        ''',
        id=id)

        if rows:
            row = rows[0]
            return Purchase(row[0], row[1], row[2], row[3])
        return None

    @staticmethod
    def get_all_by_uid_since(user_id, since):
        rows = app.db.execute('''
            SELECT id, uid, pid, time_purchased
            FROM Purchases
            WHERE uid = :uid
              AND time_purchased >= :since
            ORDER BY time_purchased DESC
        ''',
        uid=uid,
        since=since)

        return [Purchase(row[0], row[1], row[2], row[3]) for row in rows]
