from flask import Blueprint, jsonify, render_template
from app.models.feedback import Feedback

bp = Blueprint('feedback', __name__)

@bp.route('/feedback/<int:uid>')
def feedback_json(uid):
    items = Feedback.recent_by_user(uid)
    return jsonify([item.__dict__ for item in items])

@bp.route('/feedback/view/<int:uid>')
def feedback_view(uid):
    items = Feedback.recent_by_user(uid)
    return render_template('feedback.html', uid=uid, items=items)
