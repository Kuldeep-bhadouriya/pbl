"""SQLAlchemy database models and demo seeding helpers."""

from __future__ import annotations

from datetime import date, datetime, timezone
import json
from pathlib import Path
import pandas as pd
from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()

VALID_ROLES = ("admin", "user", "management")


def _utcnow() -> datetime:
    """Return current naive UTC timestamp for consistent SQLite/Postgres defaults."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    """Application user supporting role-based access control."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user")
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    records = db.relationship("WastageRecord", backref="owner", lazy=True)
    predictions = db.relationship("PredictionHistory", backref="owner", lazy=True)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)


class WastageRecord(db.Model):
    """Historical resource utilization and wastage record."""

    __tablename__ = "wastage_records"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    record_date = db.Column(db.Date, nullable=False, index=True)
    sector = db.Column(db.String(50), nullable=False, index=True)
    item_name = db.Column(db.String(120), nullable=False, index=True)
    quantity_supplied = db.Column(db.Float, nullable=False)
    quantity_used = db.Column(db.Float, nullable=False)
    quantity_wasted = db.Column(db.Float, nullable=False)
    storage_days = db.Column(db.Integer, nullable=False, default=0)
    temperature_c = db.Column(db.Float, nullable=False, default=22.0)
    unit_cost = db.Column(db.Float, nullable=False, default=0.0)
    wastage_pct = db.Column(db.Float, nullable=False, default=0.0)
    cost_loss = db.Column(db.Float, nullable=False, default=0.0)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)


class PredictionHistory(db.Model):
    """Persisted AI prediction outputs and reduction recommendations."""

    __tablename__ = "prediction_history"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow, index=True)
    sector = db.Column(db.String(50), nullable=False)
    item_name = db.Column(db.String(120), nullable=False)
    quantity_supplied = db.Column(db.Float, nullable=False)
    storage_days = db.Column(db.Float, nullable=False, default=0.0)
    temperature_c = db.Column(db.Float, nullable=False, default=22.0)
    unit_cost = db.Column(db.Float, nullable=False, default=0.0)
    predicted_waste = db.Column(db.Float, nullable=False)
    wastage_pct = db.Column(db.Float, nullable=False)
    risk_level = db.Column(db.String(20), nullable=False)
    estimated_cost_loss = db.Column(db.Float, nullable=False)
    potential_savings = db.Column(db.Float, nullable=False)
    recommendations_json = db.Column(db.Text, nullable=False, default="[]")

    @property
    def recommendations(self) -> list[str]:
        return json.loads(self.recommendations_json or "[]")


DEMO_USERS = [
    ("Admin User", "admin@wastage.local", "Admin@123", "admin"),
    ("Industry Operator", "user@wastage.local", "User@123", "user"),
    ("Management Viewer", "management@wastage.local", "Manage@123", "management"),
]


def seed_demo_data(sample_csv_path: Path | None = None, max_seed_rows: int = 200) -> None:
    """Idempotently seed demo user accounts and initial wastage history."""
    created_users = False
    for name, email, raw_password, role in DEMO_USERS:
        if not User.query.filter_by(email=email).first():
            account = User(name=name, email=email, role=role)
            account.set_password(raw_password)
            db.session.add(account)
            created_users = True

    if created_users:
        db.session.commit()

    if WastageRecord.query.count() == 0 and sample_csv_path and sample_csv_path.exists():
        admin = User.query.filter_by(email="admin@wastage.local").first()
        owner_id = admin.id if admin else None
        df = pd.read_csv(sample_csv_path).head(max_seed_rows)

        records = []
        for _, row in df.iterrows():
            supplied = float(row["quantity_supplied"])
            wasted = float(row["quantity_wasted"])
            used = float(row["quantity_used"])
            unit_cost = float(row["unit_cost"])
            parsed_date = pd.to_datetime(row["date"], errors="coerce")
            rec_date = parsed_date.date() if pd.notna(parsed_date) else date.today()
            wastage_pct = round((wasted / supplied * 100.0) if supplied > 0 else 0.0, 2)

            records.append(
                WastageRecord(
                    user_id=owner_id,
                    record_date=rec_date,
                    sector=str(row["sector"]).strip(),
                    item_name=str(row["item_name"]).strip(),
                    quantity_supplied=supplied,
                    quantity_used=used,
                    quantity_wasted=wasted,
                    storage_days=int(row["storage_days"]),
                    temperature_c=float(row["temperature_c"]),
                    unit_cost=unit_cost,
                    wastage_pct=wastage_pct,
                    cost_loss=round(wasted * unit_cost, 2),
                )
            )

        db.session.bulk_save_objects(records)
        db.session.commit()

    if PredictionHistory.query.count() == 0:
        admin = User.query.filter_by(email="admin@wastage.local").first()
        owner_id = admin.id if admin else None
        demo_predictions = [
            PredictionHistory(
                user_id=owner_id,
                sector="Food",
                item_name="Fresh Vegetables",
                quantity_supplied=450.0,
                storage_days=6.0,
                temperature_c=14.5,
                unit_cost=45.0,
                predicted_waste=146.08,
                wastage_pct=32.46,
                risk_level="High",
                estimated_cost_loss=6573.60,
                potential_savings=4272.84,
                recommendations_json=json.dumps(
                    [
                        "Reduce next supply batch for Fresh Vegetables from 450.0 to ~355.0 units to cut excess waste.",
                        "Storage duration (6 days) exceeds the Food guideline (3 days); enforce FIFO stock rotation.",
                    ]
                ),
            ),
            PredictionHistory(
                user_id=owner_id,
                sector="Energy",
                item_name="HVAC Electricity (kWh)",
                quantity_supplied=550.0,
                storage_days=0.0,
                temperature_c=33.0,
                unit_cost=9.0,
                predicted_waste=86.50,
                wastage_pct=15.73,
                risk_level="Medium",
                estimated_cost_loss=778.50,
                potential_savings=506.03,
                recommendations_json=json.dumps(
                    [
                        "Ambient temperature (33.0°C) increases HVAC/power waste; enable automated thermostat schedules.",
                    ]
                ),
            ),
            PredictionHistory(
                user_id=owner_id,
                sector="Retail",
                item_name="Packaged Snacks",
                quantity_supplied=220.0,
                storage_days=10.0,
                temperature_c=23.0,
                unit_cost=25.0,
                predicted_waste=11.40,
                wastage_pct=5.18,
                risk_level="Low",
                estimated_cost_loss=285.00,
                potential_savings=185.25,
                recommendations_json=json.dumps(
                    [
                        "Utilization for Packaged Snacks is within healthy bounds (5.2% waste). Maintain current replenishment schedule.",
                    ]
                ),
            ),
        ]
        db.session.bulk_save_objects(demo_predictions)
        db.session.commit()
