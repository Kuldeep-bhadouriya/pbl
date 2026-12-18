"""End-to-end walkthrough and edge-case tests for Phase 5 readiness."""

from __future__ import annotations

import io
from pathlib import Path
from app import create_app
from models.db_models import PredictionHistory, WastageRecord


def _make_client(tmp_path: Path):
    db_file = tmp_path / "test_e2e.db"
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_file.as_posix()}",
            "WTF_CSRF_ENABLED": False,
        }
    )
    return app, app.test_client()


def test_full_viva_walkthrough_and_health(tmp_path: Path):
    app, client = _make_client(tmp_path)

    # 1. Health check endpoint is publicly reachable
    health = client.get("/health")
    assert health.status_code == 200
    assert health.get_json() == {"status": "ok"}

    # 2. Root redirects unauthenticated users to login
    root = client.get("/", follow_redirects=False)
    assert root.status_code == 302
    assert "/login" in root.headers["Location"]

    # 3. Demo predictions are seeded alongside historical records
    with app.app_context():
        initial_records = WastageRecord.query.count()
        initial_preds = PredictionHistory.query.count()
        assert initial_records == 200
        assert initial_preds == 3

    # 4. Login as Industry User and upload data/demo_upload.csv
    login = client.post(
        "/login",
        data={"email": "user@wastage.local", "password": "User@123"},
        follow_redirects=True,
    )
    assert login.status_code == 200

    demo_csv_path = Path(__file__).resolve().parent.parent / "data" / "demo_upload.csv"
    with demo_csv_path.open("rb") as f:
        upload = client.post(
            "/upload",
            data={"mode": "csv", "file": (f, "demo_upload.csv")},
            content_type="multipart/form-data",
            follow_redirects=True,
        )
    assert upload.status_code == 200
    assert b"Successfully imported 10 records" in upload.data

    # 5. Summary API reflects imported rows
    summary = client.get("/api/summary")
    assert summary.status_code == 200
    assert summary.get_json()["kpis"]["total_records"] == initial_records + 10

    # 6. Run live prediction and inspect reports + CSV export
    pred = client.post(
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
    assert pred.status_code == 200
    assert b"Actionable Optimization Recommendations" in pred.data

    reports = client.get("/reports")
    assert reports.status_code == 200
    assert b"Recent AI Predictions" in reports.data

    exported = client.get("/export/csv")
    assert exported.status_code == 200
    assert b"Fresh Vegetables" in exported.data


def test_edge_cases_and_unseen_category_prediction(tmp_path: Path):
    _, client = _make_client(tmp_path)
    client.post("/login", data={"email": "user@wastage.local", "password": "User@123"})

    # Reject manual entry where quantity_used > quantity_supplied
    bad_manual = client.post(
        "/upload",
        data={
            "mode": "manual",
            "date": "2026-12-15",
            "sector": "Food",
            "item_name": "Dairy Products",
            "quantity_supplied": "100",
            "quantity_used": "150",
            "storage_days": "2",
            "temperature_c": "4.0",
            "unit_cost": "60.0",
        },
    )
    assert bad_manual.status_code == 400
    assert b"quantity_used cannot exceed quantity_supplied" in bad_manual.data

    # Reject empty CSV cleanly
    empty_csv = client.post(
        "/upload",
        data={"mode": "csv", "file": (io.BytesIO(b""), "empty.csv")},
        content_type="multipart/form-data",
    )
    assert empty_csv.status_code == 400

    # Unseen item_name in prediction does not crash OneHotEncoder
    unseen_pred = client.post(
        "/api/predict",
        json={
            "date": "2026-12-15",
            "sector": "Agriculture",
            "item_name": "Organic Tomatoes",
            "quantity_supplied": 300,
            "storage_days": 5,
            "temperature_c": 12.0,
            "unit_cost": 40.0,
        },
    )
    assert unseen_pred.status_code == 200
    body = unseen_pred.get_json()["prediction"]
    assert 0.0 <= body["predicted_waste"] <= 300.0
    assert len(body["recommendations"]) >= 1
