from flask import (
    Blueprint, jsonify, render_template,
    request, redirect, url_for, flash
)
from flask_login import current_user, login_required

from app.models.feedback import Feedback
from app.models.user import User

bp = Blueprint('feedback', __name__)


# ========= M3：最近 5 条 JSON =========
@bp.route('/feedback/<int:uid>')
def feedback_json(uid):
    items = Feedback.recent_by_user(uid)
    return jsonify([item.__dict__ for item in items])


# ========= M4：查看某个用户的全部反馈（HTML） =========
@bp.route('/feedback/view/<int:uid>')
def feedback_view(uid):
    """
    查看指定 uid 的所有反馈（产品 + 卖家），按时间降序
    """
    items = Feedback.all_by_user(uid)
    return render_template('feedback.html', uid=uid, items=items)


# ========= M4：当前登录用户的“我的反馈” =========
@bp.route('/feedback/my')
@login_required
def feedback_my():
    items = Feedback.all_by_user(current_user.id)
    return render_template('feedback.html', uid=current_user.id, items=items)


# ========= 产品评价：提交 / 更新 =========
@bp.route("/product/<int:pid>/review", methods=["POST"])
@login_required
def submit_product_review(pid):
    rating_str = request.form.get("rating", "").strip()
    comment = request.form.get("comment", "").strip()

    try:
        rating = int(rating_str)
    except ValueError:
        flash("Rating must be an integer between 1 and 5.")
        return redirect(request.referrer or url_for("index.index"))

    if rating < 1 or rating > 5:
        flash("Rating must be between 1 and 5.")
        return redirect(request.referrer or url_for("index.index"))

    Feedback.upsert_product_feedback(
        uid=current_user.id,
        pid=pid,
        rating=rating,
        comment=comment
    )

    flash("Your product review has been saved.")
    return redirect(request.referrer or url_for("index.index"))


# ========= 产品评价：删除 =========
@bp.route("/product/<int:pid>/review/delete", methods=["POST"])
@login_required
def delete_product_review(pid):
    Feedback.delete_product_feedback(
        uid=current_user.id,
        pid=pid
    )

    flash("Your product review has been deleted.")
    return redirect(request.referrer or url_for("index.index"))


# ========= 卖家详情 + 卖家评价列表 =========
@bp.route("/sellers/<int:sid>", methods=["GET"])
def seller_detail(sid):
    """
    显示某个 seller 的信息 + 评价列表 + 平均得分。
    """
    seller = User.get(sid)
    if not seller:
        flash("Seller not found.")
        return redirect(url_for("index.index"))

    reviews = Feedback.get_for_seller(sid)
    avg_rating, review_count = Feedback.get_seller_stats(sid)

    my_feedback = None
    allowed_to_review = False
    if current_user.is_authenticated:
        allowed_to_review = Feedback.user_has_purchased_from_seller(
            current_user.id, sid
        )
        if allowed_to_review:
            my_feedback = Feedback.get_user_seller_feedback(
                current_user.id, sid
            )

    return render_template(
        "seller_detail.html",
        seller=seller,
        reviews=reviews,
        avg_rating=avg_rating,
        review_count=review_count,
        allowed_to_review=allowed_to_review,
        my_feedback=my_feedback,
    )


# ========= 卖家评价：提交 / 更新 =========
@bp.route("/sellers/<int:sid>/review", methods=["POST"])
@login_required
def submit_seller_review(sid):
    # 先检查这个用户是否真的买过该卖家的东西
    if not Feedback.user_has_purchased_from_seller(current_user.id, sid):
        flash("You can only review sellers you have purchased from.")
        return redirect(url_for("feedback.seller_detail", sid=sid))

    rating_str = request.form.get("rating", "").strip()
    comment = request.form.get("comment", "").strip()

    try:
        rating = int(rating_str)
    except ValueError:
        flash("Rating must be an integer between 1 and 5.")
        return redirect(url_for("feedback.seller_detail", sid=sid))

    if rating < 1 or rating > 5:
        flash("Rating must be between 1 and 5.")
        return redirect(url_for("feedback.seller_detail", sid=sid))

    Feedback.upsert_seller_feedback(
        uid=current_user.id,
        sid=sid,
        rating=rating,
        comment=comment
    )

    flash("Your seller review has been saved.")
    return redirect(url_for("feedback.seller_detail", sid=sid))


# ========= 卖家评价：删除 =========
@bp.route("/sellers/<int:sid>/review/delete", methods=["POST"])
@login_required
def delete_seller_review(sid):
    Feedback.delete_seller_feedback(
        uid=current_user.id,
        sid=sid
    )

    flash("Your seller review has been deleted.")
    return redirect(url_for("feedback.seller_detail", sid=sid))


# ========= 对任意一条 review 点“Helpful” =========
@bp.route("/reviews/<int:fid>/helpful", methods=["POST"])
@login_required
def mark_review_helpful(fid):
    """
    当前登录用户给 fid 这条评价点“有用”。
    然后重定向回来源页面（产品 / seller）。
    """
    Feedback.vote_helpful(current_user.id, fid, value=1)

    ref = request.referrer or url_for("index.index")
    return redirect(ref)
