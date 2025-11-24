from flask import current_app as app


class Purchase:
    def __init__(self, id, uid, pid, time_purchased):
        self.id = id
        self.uid = uid
        self.pid = pid
        self.time_purchased = time_purchased

    @staticmethod
    def get(id):
        rows = app.db.execute('''
SELECT id, user_id, pid, time_purchased
FROM Purchases
WHERE id = :id
''',
                              id=id)
        if rows:
            # Map user_id to uid for backward compatibility
            row = rows[0]
            return Purchase(row[0], row[1], row[2], row[3])
        return None

    @staticmethod
    def get_all_by_uid_since(uid, since):
        rows = app.db.execute('''
SELECT id, user_id, pid, time_purchased
FROM Purchases
WHERE user_id = :uid
AND time_purchased >= :since
ORDER BY time_purchased DESC
''',
                              uid=uid,
                              since=since)
        return [Purchase(row[0], row[1], row[2], row[3]) for row in rows]
