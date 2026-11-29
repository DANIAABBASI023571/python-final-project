import os
from flask import Flask, render_template
from config import config_by_name
from extensions import db
from utils.decorators import get_current_user
from models import Notification

def create_app(config_name=None):
    """Application factory for Hospital Management System."""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')

    app = Flask(__name__)
    app.config.from_object(config_by_name.get(config_name, config_by_name['default']))

    # Initialize extensions
    db.init_app(app)

    # Register Blueprints
    from routes.auth_routes import auth_bp
    from routes.portal_routes import portals_bp
    from routes.patient_routes import patient_bp
    from routes.doctor_routes import doctor_bp
    from routes.department_routes import department_bp
    from routes.appointment_routes import appointment_bp
    from routes.medical_record_routes import medical_record_bp
    from routes.prescription_routes import prescription_bp
    from routes.lab_routes import lab_bp
    from routes.billing_routes import billing_bp
    from routes.analytics_routes import analytics_bp
    from routes.admin_routes import admin_bp
    from routes.notification_routes import notification_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(portals_bp)
    app.register_blueprint(patient_bp)
    app.register_blueprint(doctor_bp)
    app.register_blueprint(department_bp)
    app.register_blueprint(appointment_bp)
    app.register_blueprint(medical_record_bp)
    app.register_blueprint(prescription_bp)
    app.register_blueprint(lab_bp)
    app.register_blueprint(billing_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(notification_bp)

    # Global context processor for navigation, user badge, and notifications
    @app.context_processor
    def inject_context():
        user = get_current_user()
        unread_count = 0
        if user:
            unread_count = Notification.query.filter_by(user_id=user.id, is_read=False).count()
        return dict(current_user=user, unread_notifications_count=unread_count)

    # Error handlers
    @app.errorhandler(403)
    def forbidden(e):
        return render_template('errors/403.html'), 403

    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        db.session.rollback()
        return render_template('errors/500.html'), 500

    # Ensure database tables exist
    with app.app_context():
        db.create_all()

    return app

app = create_app()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
