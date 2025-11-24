from flask import current_app as app


class Feedback:
    def __init__(self, fid, uid, target_type, target_id,
                 rating, comment, time_posted, time_updated=None):
        self.fid = fid
        self.uid = uid
        self.target_type = target_type
        self.target_id = target_id
        self.rating = rating
        self.comment = comment
        self.time_posted = time_posted
        self.time_updated = time_updated or time_posted
        # 可选属性：后面 get_for_xxx 时会手动加上
        self.helpful = 0

    # ========= M3：最近 5 条（保持原样） =========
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

    # ========= M4：该用户所有反馈（产品 + 卖家） =========
    @staticmethod
    def all_by_user(uid):
        rows = app.db.execute("""
            SELECT fid, uid, target_type, target_id, rating,
                   comment, time_posted, time_updated
            FROM Feedback
            WHERE uid = :uid
            ORDER BY time_posted DESC
        """, uid=uid)
        return [Feedback(*row) for row in rows]

    # ========= 产品相关 =========
    @staticmethod
    def get_for_product(pid):
        """
        返回该产品的所有评价，并按：
        1) helpful 数量（降序）
        2) time_posted（降序）
        排序。
        """
        rows = app.db.execute("""
            SELECT
              f.fid, f.uid, f.target_type, f.target_id,
              f.rating, f.comment, f.time_posted, f.time_updated,
              COALESCE(SUM(v.value), 0) AS helpful
            FROM Feedback f
            LEFT JOIN feedback_votes v ON v.fid = f.fid
            WHERE f.target_type = 'product'
              AND f.target_id   = :pid
            GROUP BY f.fid, f.uid, f.target_type, f.target_id,
                     f.rating, f.comment, f.time_posted, f.time_updated
            ORDER BY helpful DESC, f.time_posted DESC
        """, pid=pid)

        feedbacks = []
        for row in rows:
            fb = Feedback(*row[:-1])  # 最后一个是 helpful
            fb.helpful = int(row[-1])
            feedbacks.append(fb)
        return feedbacks

    @staticmethod
    def get_user_product_feedback(uid, pid):
        rows = app.db.execute("""
            SELECT fid, uid, target_type, target_id, rating,
                   comment, time_posted, time_updated
            FROM Feedback
            WHERE uid         = :uid
              AND target_type = 'product'
              AND target_id   = :pid
        """, uid=uid, pid=pid)

        return Feedback(*rows[0]) if rows else None

    @staticmethod
    def upsert_product_feedback(uid, pid, rating, comment):
        rows = app.db.execute("""
            INSERT INTO Feedback (uid, target_type, target_id, rating, comment)
            VALUES (:uid, 'product', :pid, :rating, :comment)
            ON CONFLICT (uid, target_type, target_id)
            DO UPDATE SET
                rating       = EXCLUDED.rating,
                comment      = EXCLUDED.comment,
                time_updated = (current_timestamp AT TIME ZONE 'UTC')
            RETURNING fid, uid, target_type, target_id, rating,
                      comment, time_posted, time_updated
        """, uid=uid, pid=pid, rating=rating, comment=comment)

        return Feedback(*rows[0]) if rows else None

    @staticmethod
    def delete_product_feedback(uid, pid):
        app.db.execute("""
            DELETE FROM Feedback
            WHERE uid         = :uid
              AND target_type = 'product'
              AND target_id   = :pid
        """, uid=uid, pid=pid)

    @staticmethod
    def get_product_stats(pid):
        rows = app.db.execute("""
            SELECT AVG(rating), COUNT(*)
            FROM Feedback
            WHERE target_type = 'product'
              AND target_id   = :pid
        """, pid=pid)

        avg_rating, count = rows[0]
        return (float(avg_rating) if avg_rating is not None else 0.0,
                count)

    # ========= 卖家相关 =========
    @staticmethod
    def get_for_seller(sid):
        rows = app.db.execute("""
            SELECT
              f.fid, f.uid, f.target_type, f.target_id,
              f.rating, f.comment, f.time_posted, f.time_updated,
              COALESCE(SUM(v.value), 0) AS helpful
            FROM Feedback f
            LEFT JOIN feedback_votes v ON v.fid = f.fid
            WHERE f.target_type = 'seller'
              AND f.target_id   = :sid
            GROUP BY f.fid, f.uid, f.target_type, f.target_id,
                     f.rating, f.comment, f.time_posted, f.time_updated
            ORDER BY helpful DESC, f.time_posted DESC
        """, sid=sid)

        feedbacks = []
        for row in rows:
            fb = Feedback(*row[:-1])
            fb.helpful = int(row[-1])
            feedbacks.append(fb)
        return feedbacks

    @staticmethod
    def get_user_seller_feedback(uid, sid):
        rows = app.db.execute("""
            SELECT fid, uid, target_type, target_id, rating,
                   comment, time_posted, time_updated
            FROM Feedback
            WHERE uid         = :uid
              AND target_type = 'seller'
              AND target_id   = :sid
        """, uid=uid, sid=sid)

        return Feedback(*rows[0]) if rows else None

    @staticmethod
    def upsert_seller_feedback(uid, sid, rating, comment):
        rows = app.db.execute("""
            INSERT INTO Feedback (uid, target_type, target_id, rating, comment)
            VALUES (:uid, 'seller', :sid, :rating, :comment)
            ON CONFLICT (uid, target_type, target_id)
            DO UPDATE SET
                rating       = EXCLUDED.rating,
                comment      = EXCLUDED.comment,
                time_updated = (current_timestamp AT TIME ZONE 'UTC')
            RETURNING fid, uid, target_type, target_id, rating,
                      comment, time_posted, time_updated
        """, uid=uid, sid=sid, rating=rating, comment=comment)

        return Feedback(*rows[0]) if rows else None

    @staticmethod
    def delete_seller_feedback(uid, sid):
        app.db.execute("""
            DELETE FROM Feedback
            WHERE uid         = :uid
              AND target_type = 'seller'
              AND target_id   = :sid
        """, uid=uid, sid=sid)

    @staticmethod
    def get_seller_stats(sid):
        rows = app.db.execute("""
            SELECT AVG(rating), COUNT(*)
            FROM Feedback
            WHERE target_type = 'seller'
              AND target_id   = :sid
        """, sid=sid)

        avg_rating, count = rows[0]
        return (float(avg_rating) if avg_rating is not None else 0.0,
                count)

    # ========= 只允许"买过这个 seller 的人"评价 =========
    @staticmethod
    def user_has_purchased_from_seller(uid, sid) -> bool:
        # Check both OrderItems (new system) and Purchases (legacy)
        # First check OrderItems
        rows = app.db.execute("""
            SELECT EXISTS (
                SELECT 1
                FROM OrderItems oi
                JOIN Orders o ON oi.order_id = o.id
                WHERE o.buyer_id = :uid
                  AND oi.seller_id = :sid
            )
        """, uid=uid, sid=sid)
        
        if rows and rows[0][0]:
            return True
        
        # Also check Purchases table (legacy data) - use user_id instead of uid
        rows = app.db.execute("""
            SELECT EXISTS (
                SELECT 1
                FROM Purchases pu
                JOIN Inventory i ON pu.pid = i.product_id
                WHERE pu.user_id = :uid
                  AND i.seller_id = :sid
            )
        """, uid=uid, sid=sid)

        return bool(rows[0][0]) if rows else False

    # ========= Helpful 投票 =========
    @staticmethod
    def vote_helpful(uid, fid, value: int = 1):
        """
        给某条 feedback 点“有用”。目前只支持 value = 1，
        重复点击会覆盖为 1，不会报错。
        """
        app.db.execute("""
            INSERT INTO feedback_votes (uid, fid, value)
            VALUES (:uid, :fid, :value)
            ON CONFLICT (uid, fid)
            DO UPDATE SET
              value      = :value,
              time_voted = (current_timestamp AT TIME ZONE 'UTC')
        """, uid=uid, fid=fid, value=value)
