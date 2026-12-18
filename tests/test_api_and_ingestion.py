"""Tests for Phase 3 CSV ingestion, manual entry, prediction APIs, summary, and export."""

from __future__ import annotations

import io
from pathlib import Path
from app import create_app
from models.db_models import PredictionHistory, WastageRecord


def _make_client(tmp_path: Path):
    db_file = tmp_path / "test_phase3.db"
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_file.as_posix()}",
            "WTF_CSRF_ENABLED": False,
        }
    )
    return app, app.test_client()


def _login(client, email: str, password: str):
    return client.post("/login", data={"email": email, "password": password})


def test_csv_upload_and_validation(tmp_path: Path):
    app, client = _make_client(tmp_path)
    _login(client, "user@wastage.local", "User@123")

    with app.app_context():
        before_count = WastageRecord.query.count()

    valid_csv = (
        "date,sector,item_name,quantity_supplied,quantity_used,quantity_wasted,storage_days,temperature_c,unit_cost\n"
        "2026-12-10,Food,Fresh Vegetables,200,170,30,4,9.0,45.0\n"
        "2026-12-11,Retail,Packaged Snacks,300,285,15,12,23.0,25.0\n"
    )
    resp = client.post(
        "/upload",
        data={"mode": "csv", "file": (io.BytesIO(valid_csv.encode("utf-8")), "batch.csv")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Successfully imported 2 records" in resp.data

    with app.app_context():
        assert WastageRecord.query.count() == before_count + 2

    bad_csv = "date,sector\n2026-12-10,Food\n"
    bad_resp = client.post(
        "/upload",
        data={"mode": "csv", "file": (io.BytesIO(bad_csv.encode("utf-8")), "bad.csv")},
        content_type="multipart/form-data",
    )
    assert bad_resp.status_code == 400
    assert b"missing required columns" in bad_resp.data


def test_manual_entry_and_predict_api(tmp_path: Path):
    app, client = _make_client(tmp_path)
    _login(client, "user@wastage.local", "User@123")

    with app.app_context():
        before_predictions = PredictionHistory.query.count()

    manual_resp = client.post(
        "/upload",
        data={
            "mode": "manual",
            "date": "2026-12-12",
            "sector": "Energy",
            "item_name": "HVAC Electricity (kWh)",
            "quantity_supplied": "500",
            "quantity_used": "440",
            "storage_days": "0",
            "temperature_c": "31.0",
            "unit_cost": "9.0",
        },
        follow_redirects=True,
    )
    assert manual_resp.status_code == 200
    assert b"Wastage record logged successfully" in manual_resp.data

    api_resp = client.post(
        "/api/predict",
        json={
            "date": "2026-12-15",
            "sector": "Food",
            "item_name": "Fresh Vegetables",
            "quantity_supplied": 420,
            "storage_days": 5,
            "temperature_c": 14.0,
            "unit_cost": 45.0,
        },
    )
    assert api_resp.status_code == 200
    payload = api_resp.get_json()
    pred = payload["prediction"]
    assert 0.0 <= pred["predicted_waste"] <= 420.0
    assert pred["risk_level"] in {"Low", "Medium", "High"}
    assert len(pred["recommendations"]) >= 1

    with app.app_context():
        assert PredictionHistory.query.count() == before_predictions + 1


def test_management_readonly_summary_and_export(tmp_path: Path):
    _, client = _make_client(tmp_path)
    _login(client, "management@wastage.local", "Manage@123")

    # Management cannot upload or trigger mutations
    assert client.post("/upload", data={"mode": "manual"}).status_code == 403
    assert client.post("/api/predict", json={"sector": "Food"}).status_code == 403

    # Management can view summary, reports, and export CSV
    summary_resp = client.get("/api/summary?sector=Food")
    assert summary_resp.status_code == 200
    data = summary_resp.get_json()
    assert data["kpis"]["total_records"] > 0
    assert len(data["by_sector"]) == 1
    assert data["by_sector"][0]["sector"] == "Food"

    reports_resp = client.get("/reports?sector=Food")
    assert reports_resp.status_code == 200
    assert b"Wastage & Prediction Reports" in reports_resp.data

    export_resp = client.get("/export/csv?sector=Food")
    assert export_resp.status_code == 200
    assert "text/csv" in export_resp.content_type
    assert "wastage_report_food.csv" in export_resp.headers["Content-Disposition"]
    assert b"quantity_supplied,quantity_used,quantity_wasted" in export_resp.data
