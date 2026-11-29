from flask import Blueprint, render_template, redirect, url_for, flash, jsonify
from extensions import db
from models import Notification
from utils.decorators import login_required, get_current_user

notification_bp = Blueprint('notifications', __name__, url_prefix='/notifications')

@notification_bp.route('/')
@login_required
def index():
    """List notifications for current user."""
    user = get_current_user()
    notifications = Notification.query.filter_by(user_id=user.id).order_by(Notification.created_at.desc()).all()
    return render_template('notifications/index.html', notifications=notifications)

@notification_bp.route('/<int:id>/mark-read')
@login_required
def mark_read(id):
    """Mark a notification as read and redirect to link if present."""
    user = get_current_user()
    notif = db.session.get(Notification, id)
    if notif and notif.user_id == user.id:
        notif.is_read = True
        db.session.commit()
        if notif.link:
            return redirect(notif.link)
    return redirect(url_for('notifications.index'))

@notification_bp.route('/mark-all-read', methods=['POST'])
@login_required
def mark_all_read():
    """Mark all unread notifications as read."""
    user = get_current_user()
    Notification.query.filter_by(user_id=user.id, is_read=False).update({'is_read': True})
    db.session.commit()
    flash('All notifications marked as read.', 'info')
    return redirect(url_for('notifications.index'))
