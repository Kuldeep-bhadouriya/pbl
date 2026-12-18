"""Authentication and user-management routes."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from auth.decorators import role_required
from models.db_models import User, db

auth_bp = Blueprint("auth", __name__)

SELF_REGISTER_ROLES = ("user", "management")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate an existing user and start a session."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            flash(f"Welcome back, {user.name} ({user.role}).", "success")
            next_url = request.args.get("next")
            return redirect(next_url or url_for("dashboard"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new standard user or management viewer account."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "user").strip().lower()

        if role not in SELF_REGISTER_ROLES:
            role = "user"

        if not name or not email or len(password) < 6:
            flash("Provide name, valid email, and a password of at least 6 characters.", "warning")
            return render_template("register.html")

        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "warning")
            return render_template("register.html")

        user = User(name=name, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        login_user(user)
        flash("Account created successfully.", "success")
        return redirect(url_for("dashboard"))

    return render_template("register.html")


@auth_bp.route("/logout")
@login_required
def logout():
    """Log out the current user."""
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/admin/users", methods=["GET", "POST"])
@role_required("admin")
def manage_users():
    """Admin-only view to inspect users and update roles."""
    if request.method == "POST":
        target_id = request.form.get("user_id", type=int)
        new_role = request.form.get("role", "").strip().lower()
        target_user = db.session.get(User, target_id) if target_id else None

        if target_user and new_role in ("admin", "user", "management"):
            if target_user.id == current_user.id and new_role != "admin":
                flash("You cannot demote your own active admin account.", "warning")
            else:
                target_user.role = new_role
                db.session.commit()
                flash(f"Updated role for {target_user.email} to {new_role}.", "success")

        return redirect(url_for("auth.manage_users"))

    users = User.query.order_by(User.created_at.asc()).all()
    return render_template("admin_users.html", users=users)
