"""Tests for Phase 4 interactive dashboard UI, charts data, and custom error pages."""

from __future__ import annotations

from pathlib import Path
from app import create_app


def _make_client(tmp_path: Path):
    db_file = tmp_path / "test_phase4.db"
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_file.as_posix()}",
            "WTF_CSRF_ENABLED": False,
        }
    )
    return app, app.test_client()


def test_dashboard_charts_and_model_comparison_render(tmp_path: Path):
    _, client = _make_client(tmp_path)
    client.post("/login", data={"email": "admin@wastage.local", "password": "Admin@123"})

    resp = client.get("/dashboard")
    assert resp.status_code == 200
    assert b"trendChart" in resp.data
    assert b"sectorChart" in resp.data
    assert b"topItemsChart" in resp.data
    assert b"js/charts.js" in resp.data
    assert b"css/style.css" in resp.data
    assert b"Random Forest" in resp.data

    # Static assets resolve
    assert client.get("/static/css/style.css").status_code == 200
    assert client.get("/static/js/charts.js").status_code == 200

    # Window + sector filtering endpoint
    filtered = client.get("/api/summary?sector=Food&days=30")
    assert filtered.status_code == 200
    data = filtered.get_json()
    assert "kpis" in data and "trend" in data and "top_items" in data


def test_predict_page_and_custom_error_pages(tmp_path: Path):
    _, client = _make_client(tmp_path)
    client.post("/login", data={"email": "user@wastage.local", "password": "User@123"})

    pred_resp = client.post(
        "/predict",
        data={
            "date": "2026-12-15",
            "sector": "Food",
            "item_name": "Fresh Vegetables",
            "quantity_supplied": "450",
            "storage_days": "6",
            "temperature_c": "14.5",
            "unit_cost": "45.0",
        },
    )
    assert pred_resp.status_code == 200
    assert b"predictionSplitChart" in pred_resp.data
    assert b"Actionable Optimization Recommendations" in pred_resp.data

    # Custom 403 error page for non-admin accessing /admin/users
    forbidden_resp = client.get("/admin/users")
    assert forbidden_resp.status_code == 403
    assert b"403" in forbidden_resp.data

    # Custom 404 error page
    not_found_resp = client.get("/nonexistent-route")
    assert not_found_resp.status_code == 404
    assert b"404" in not_found_resp.data
