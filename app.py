"""Main Flask application factory for AI-Driven Wastage Reduction Model."""

from __future__ import annotations

from flask import Flask, redirect, render_template, url_for
from flask_login import LoginManager, current_user, login_required

from auth.routes import auth_bp
from config import Config
from models.db_models import User, db, seed_demo_data
from routes.wastage import wastage_bp
from services.wastage_service import compute_summary_analytics

login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message_category = "info"


@login_manager.user_loader
def load_user(user_id: str) -> User | None:
    return db.session.get(User, int(user_id))


def create_app(test_config: dict | None = None) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    login_manager.init_app(app)
    app.register_blueprint(auth_bp)
    app.register_blueprint(wastage_bp)

    @app.route("/")
    def index():
        if current_user.is_authenticated:
            return redirect(url_for("dashboard"))
        return redirect(url_for("auth.login"))

    @app.route("/health")
    def health():
        return {"status": "ok"}, 200

    @app.route("/dashboard")
    @login_required
    def dashboard():
        summary = compute_summary_analytics()
        return render_template("dashboard.html", summary=summary)

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(_error):
        return render_template("errors/500.html"), 500

    with app.app_context():
        db.create_all()
        if not app.config.get("SKIP_SEED"):
            seed_demo_data(app.config.get("SAMPLE_DATA_PATH"))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
