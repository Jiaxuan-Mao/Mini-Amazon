from flask import current_app as app

class Feedback:
    def __init__(self, fid, uid, target_type, target_id, rating, comment, time_posted):
        self.fid = fid
        self.uid = uid
        self.target_type = target_type
        self.target_id = target_id
        self.rating = rating
        self.comment = comment
        self.time_posted = time_posted

    @staticmethod
    def recent_by_user(uid):
        rows = app.db.execute("""
            SELECT fid, uid, target_type, target_id, rating, comment, time_posted
            FROM Feedback
            WHERE uid = :uid
            ORDER BY time_posted DESC
            LIMIT 5
        """, uid=uid)
        return [Feedback(*row) for row in rows]
