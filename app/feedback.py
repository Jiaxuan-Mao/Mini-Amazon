from flask import (
    Blueprint, jsonify, render_template,
    request, redirect, url_for, flash, current_app as app
)
from flask_login import current_user, login_required

from app.models.feedback import Feedback
from app.models.user import User

bp = Blueprint('feedback', __name__)


# ========= JSON（M3：最近 5 条） =========
@bp.route('/feedback/<int:uid>')
def feedback_json(uid):
    items = Feedback.recent_by_user(uid)
    return jsonify([item.__dict__ for item in items])


# ========= 查看指定用户全部历史反馈 =========
@bp.route('/feedback/view/<int:uid>')
def feedback_view(uid):
    items = Feedback.all_by_user(uid)
    return render_template('feedback.html', uid=uid, items=items)


# ========= 当前用户的 My Feedback =========
@bp.route('/feedback/my')
@login_required
def feedback_my():
    items = Feedback.all_by_user(current_user.id)
    return render_template('feedback.html', uid=current_user.id, items=items)


# ========= 提交产品评价 =========
@bp.route("/product/<int:pid>/review", methods=["POST"])
@login_required
def submit_product_review(pid):

    rating_str = request.form.get("rating", "")
    comment = request.form.get("comment", "")

    try:
        rating = int(rating_str)
    except:
        flash("Rating must be a number 1–5.")
        return redirect(request.referrer)

    if not (1 <= rating <= 5):
        flash("Rating must be between 1 and 5.")
        return redirect(request.referrer)

    Feedback.upsert_product_feedback(
        uid=current_user.id,
        pid=pid,
        rating=rating,
        comment=comment
    )

    flash("Your product review has been saved.")
    return redirect(request.referrer)


# ========= 删除产品评价 =========
@bp.route("/product/<int:pid>/review/delete", methods=["POST"])
@login_required
def delete_product_review(pid):
    Feedback.delete_product_feedback(current_user.id, pid)
    flash("Your product review has been deleted.")
    return redirect(request.referrer)


# ========= 卖家详情（加入 pid 支持） =========
@bp.route("/sellers/<int:sid>")
def seller_detail(sid):

    # ⭐ 从 URL 获取 product id（可能为空）
    pid = request.args.get("pid")

    seller = User.get(sid)
    if not seller:
        flash("Seller not found.")
        return redirect(url_for("index.index"))

    read_only = request.args.get("read_only") == "true"

    reviews = Feedback.get_for_seller(sid)
    avg_rating, review_count = Feedback.get_seller_stats(sid)

    allowed_to_review = False
    my_feedback = None

    if current_user.is_authenticated:
        allowed_to_review = Feedback.user_has_purchased_from_seller(
            current_user.id, sid
        )
        if allowed_to_review:
            my_feedback = Feedback.get_user_seller_feedback(current_user.id, sid)

    return render_template(
        "seller_detail.html",
        seller=seller,
        reviews=reviews,
        avg_rating=avg_rating,
        review_count=review_count,
        allowed_to_review=allowed_to_review,
        my_feedback=my_feedback,
        read_only=read_only,
        pid=pid      # ⭐ 传递给模板，用于 Back to Product
    )


# ========= 提交卖家评价 =========
@bp.route("/sellers/<int:sid>/review", methods=["POST"])
@login_required
def submit_seller_review(sid):

    if not Feedback.user_has_purchased_from_seller(current_user.id, sid):
        flash("You can only review sellers you purchased from.")
        return redirect(url_for('feedback.seller_detail', sid=sid))

    rating = int(request.form.get("rating"))
    comment = request.form.get("comment", "")

    Feedback.upsert_seller_feedback(
        uid=current_user.id,
        sid=sid,
        rating=rating,
        comment=comment
    )

    flash("Your seller review has been saved.")
    return redirect(url_for('feedback.seller_detail', sid=sid))


# ========= 删除卖家评价 =========
@bp.route("/sellers/<int:sid>/review/delete", methods=["POST"])
@login_required
def delete_seller_review(sid):
    Feedback.delete_seller_feedback(current_user.id, sid)
    flash("Your seller review has been deleted.")
    return redirect(url_for('feedback.seller_detail', sid=sid))


# ========= 点 Helpful =========
@bp.route("/reviews/<int:fid>/helpful", methods=["POST"])
@login_required
def mark_review_helpful(fid):
    Feedback.vote_helpful(current_user.id, fid)
    return redirect(request.referrer)


# ========= 卖家后台：查看别人对我的评价 =========
@bp.route('/sellers/<int:sid>/feedback')
@login_required
def seller_feedback_page(sid):

    if current_user.role != 'seller' or current_user.id != sid:
        return "Unauthorized", 403

    seller_reviews = Feedback.get_for_seller(sid)

    product_reviews = []
    rows = app.db.execute("""
        SELECT f.fid, f.uid, f.target_type, f.target_id,
               f.rating, f.comment, f.time_posted, f.time_updated
        FROM Feedback f
        JOIN Inventory i ON i.product_id = f.target_id
        WHERE f.target_type = 'product'
          AND i.seller_id = :sid
        ORDER BY f.time_posted DESC
    """, sid=sid)

    for row in rows:
        product_reviews.append(Feedback(*row))

    return render_template(
        'seller_feedback.html',
        seller=current_user,
        seller_reviews=seller_reviews,
        product_reviews=product_reviews
    )
