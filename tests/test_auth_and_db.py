"""Unit and integration tests for Phase 2 database schema and role-based auth."""

from __future__ import annotations

from pathlib import Path
from app import create_app
from models.db_models import User, WastageRecord, db, seed_demo_data


def _make_test_app(tmp_path: Path):
    db_file = tmp_path / "test_wastage.db"
    return create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_file.as_posix()}",
            "WTF_CSRF_ENABLED": False,
        }
    )


def test_seed_demo_data_is_idempotent(tmp_path: Path):
    app = _make_test_app(tmp_path)
    with app.app_context():
        assert User.query.count() == 3
        initial_records = WastageRecord.query.count()
        assert initial_records > 0

        seed_demo_data(app.config.get("SAMPLE_DATA_PATH"))
        assert User.query.count() == 3
        assert WastageRecord.query.count() == initial_records


def test_register_login_logout_and_password_hash(tmp_path: Path):
    app = _make_test_app(tmp_path)
    client = app.test_client()

    resp = client.post(
        "/register",
        data={
            "name": "Test Analyst",
            "email": "analyst@example.com",
            "password": "Password123",
            "role": "management",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Wastage Overview" in resp.data

    with app.app_context():
        created = User.query.filter_by(email="analyst@example.com").first()
        assert created is not None
        assert created.role == "management"
        assert created.password_hash != "Password123"
        assert created.check_password("Password123")

    logout_resp = client.get("/logout", follow_redirects=True)
    assert logout_resp.status_code == 200
    assert b"Sign In" in logout_resp.data

    login_resp = client.post(
        "/login",
        data={"email": "analyst@example.com", "password": "Password123"},
        follow_redirects=True,
    )
    assert login_resp.status_code == 200
    assert b"Test Analyst" in login_resp.data


def test_role_based_access_control(tmp_path: Path):
    app = _make_test_app(tmp_path)
    client = app.test_client()

    # Unauthenticated user redirects to /login
    anon_resp = client.get("/admin/users", follow_redirects=False)
    assert anon_resp.status_code == 302
    assert "/login" in anon_resp.headers["Location"]

    # Standard user gets 403 on admin route
    client.post(
        "/login",
        data={"email": "user@wastage.local", "password": "User@123"},
    )
    user_admin_resp = client.get("/admin/users")
    assert user_admin_resp.status_code == 403
    client.get("/logout")

    # Admin user gets 200 and can update another user's role
    client.post(
        "/login",
        data={"email": "admin@wastage.local", "password": "Admin@123"},
    )
    admin_resp = client.get("/admin/users")
    assert admin_resp.status_code == 200
    assert b"User Role Management" in admin_resp.data

    with app.app_context():
        target = User.query.filter_by(email="user@wastage.local").first()
        target_id = target.id

    update_resp = client.post(
        "/admin/users",
        data={"user_id": target_id, "role": "management"},
        follow_redirects=True,
    )
    assert update_resp.status_code == 200
    with app.app_context():
        updated = db.session.get(User, target_id)
        assert updated.role == "management"
