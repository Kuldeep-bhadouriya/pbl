"""Services for CSV ingestion, manual entry, analytics aggregation, and export."""

from __future__ import annotations

import csv
from datetime import date, timedelta
import io
import json
from pathlib import Path
from typing import BinaryIO
import pandas as pd
from sqlalchemy import func

from models.db_models import PredictionHistory, WastageRecord, db

REQUIRED_CSV_COLUMNS = {
    "date",
    "sector",
    "item_name",
    "quantity_supplied",
    "quantity_used",
    "quantity_wasted",
    "storage_days",
    "temperature_c",
    "unit_cost",
}

METRICS_PATH = Path(__file__).resolve().parent.parent / "ml" / "model_metrics.json"


def build_wastage_record(row: dict, user_id: int | None) -> WastageRecord:
    """Validate one record dict and return an unsaved WastageRecord instance."""
    supplied = float(row["quantity_supplied"])
    used = float(row["quantity_used"])
    wasted = float(row["quantity_wasted"])
    storage_days = int(float(row.get("storage_days", 0)))
    temperature_c = float(row.get("temperature_c", 22.0))
    unit_cost = float(row.get("unit_cost", 0.0))

    if supplied <= 0:
        raise ValueError("quantity_supplied must be greater than 0.")
    if used < 0 or wasted < 0 or unit_cost < 0 or storage_days < 0:
        raise ValueError("Numeric quantities, storage_days, and unit_cost cannot be negative.")
    if used > supplied:
        raise ValueError("quantity_used cannot exceed quantity_supplied.")
    if wasted > supplied:
        raise ValueError("quantity_wasted cannot exceed quantity_supplied.")

    parsed_date = pd.to_datetime(row["date"], errors="coerce")
    if pd.isna(parsed_date):
        raise ValueError(f"Invalid date value: {row['date']!r}")

    sector = str(row["sector"]).strip()
    item_name = str(row["item_name"]).strip()
    if not sector or not item_name:
        raise ValueError("sector and item_name are required.")

    wastage_pct = round((wasted / supplied) * 100.0, 2)
    cost_loss = round(wasted * unit_cost, 2)

    return WastageRecord(
        user_id=user_id,
        record_date=parsed_date.date(),
        sector=sector,
        item_name=item_name,
        quantity_supplied=round(supplied, 2),
        quantity_used=round(used, 2),
        quantity_wasted=round(wasted, 2),
        storage_days=storage_days,
        temperature_c=round(temperature_c, 2),
        unit_cost=round(unit_cost, 2),
        wastage_pct=wastage_pct,
        cost_loss=cost_loss,
    )


def ingest_csv_file(file_stream: BinaryIO, user_id: int | None) -> int:
    """Parse, validate, and bulk-insert wastage records from an uploaded CSV stream."""
    try:
        df = pd.read_csv(file_stream)
    except Exception as exc:
        raise ValueError(f"Could not parse CSV file: {exc}") from exc

    if df.empty:
        raise ValueError("Uploaded CSV file contains no rows.")

    df.columns = [str(c).strip() for c in df.columns]
    missing = sorted(REQUIRED_CSV_COLUMNS - set(df.columns))
    if missing:
        raise ValueError(f"CSV is missing required columns: {', '.join(missing)}")

    records: list[WastageRecord] = []
    for idx, row in df.iterrows():
        try:
            records.append(build_wastage_record(row.to_dict(), user_id=user_id))
        except (ValueError, TypeError, KeyError) as exc:
            raise ValueError(f"Row {idx + 2}: {exc}") from exc

    db.session.bulk_save_objects(records)
    db.session.commit()
    return len(records)


def load_model_metrics() -> dict | None:
    """Load saved ML comparison metrics if available."""
    if not METRICS_PATH.exists():
        return None
    try:
        return json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    except Exception:
        return None


def compute_summary_analytics(
    sector: str | None = None,
    days: int | None = None,
) -> dict:
    """Aggregate KPIs, chronological trends, sector breakdown, and top wasted items."""
    query = WastageRecord.query
    if sector and sector.lower() != "all":
        query = query.filter(WastageRecord.sector == sector)

    if days and days > 0:
        latest_date = db.session.query(func.max(WastageRecord.record_date)).scalar()
        anchor = latest_date or date.today()
        cutoff = anchor - timedelta(days=days - 1)
        query = query.filter(WastageRecord.record_date >= cutoff)

    records = query.order_by(WastageRecord.record_date.asc()).all()

    total_supplied = round(sum(r.quantity_supplied for r in records), 2)
    total_wasted = round(sum(r.quantity_wasted for r in records), 2)
    total_cost_loss = round(sum(r.cost_loss for r in records), 2)
    avg_wastage_pct = round(
        (total_wasted / total_supplied * 100.0) if total_supplied > 0 else 0.0,
        2,
    )
    estimated_potential_savings = round(total_cost_loss * 0.65, 2)

    # Daily trend aggregation
    trend_map: dict[str, dict[str, float]] = {}
    sector_map: dict[str, dict[str, float]] = {}
    item_map: dict[str, dict[str, float]] = {}

    for r in records:
        d_key = r.record_date.isoformat()
        t_bucket = trend_map.setdefault(d_key, {"supplied": 0.0, "wasted": 0.0})
        t_bucket["supplied"] += r.quantity_supplied
        t_bucket["wasted"] += r.quantity_wasted

        s_bucket = sector_map.setdefault(
            r.sector, {"supplied": 0.0, "wasted": 0.0, "cost_loss": 0.0}
        )
        s_bucket["supplied"] += r.quantity_supplied
        s_bucket["wasted"] += r.quantity_wasted
        s_bucket["cost_loss"] += r.cost_loss

        i_bucket = item_map.setdefault(
            r.item_name, {"sector": r.sector, "wasted": 0.0, "cost_loss": 0.0}
        )
        i_bucket["wasted"] += r.quantity_wasted
        i_bucket["cost_loss"] += r.cost_loss

    trend = []
    for d_key in sorted(trend_map.keys()):
        vals = trend_map[d_key]
        pct = round((vals["wasted"] / vals["supplied"] * 100.0) if vals["supplied"] > 0 else 0.0, 2)
        trend.append(
            {
                "date": d_key,
                "supplied": round(vals["supplied"], 2),
                "wasted": round(vals["wasted"], 2),
                "wastage_pct": pct,
            }
        )

    by_sector = []
    for sec_name, vals in sorted(sector_map.items()):
        pct = round((vals["wasted"] / vals["supplied"] * 100.0) if vals["supplied"] > 0 else 0.0, 2)
        by_sector.append(
            {
                "sector": sec_name,
                "supplied": round(vals["supplied"], 2),
                "wasted": round(vals["wasted"], 2),
                "wastage_pct": pct,
                "cost_loss": round(vals["cost_loss"], 2),
            }
        )

    top_items = sorted(
        [
            {
                "item_name": name,
                "sector": vals["sector"],
                "wasted": round(vals["wasted"], 2),
                "cost_loss": round(vals["cost_loss"], 2),
            }
            for name, vals in item_map.items()
        ],
        key=lambda x: x["cost_loss"],
        reverse=True,
    )[:5]

    return {
        "kpis": {
            "total_records": len(records),
            "total_supplied": total_supplied,
            "total_wasted": total_wasted,
            "avg_wastage_pct": avg_wastage_pct,
            "total_cost_loss": total_cost_loss,
            "estimated_potential_savings": estimated_potential_savings,
            "total_predictions": PredictionHistory.query.count(),
        },
        "trend": trend,
        "by_sector": by_sector,
        "top_items": top_items,
        "model_metrics": load_model_metrics(),
    }


def export_records_csv(sector: str | None = None) -> str:
    """Serialize wastage records to a CSV string for download."""
    query = WastageRecord.query
    if sector and sector.lower() != "all":
        query = query.filter(WastageRecord.sector == sector)
    records = query.order_by(WastageRecord.record_date.desc()).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "date",
            "sector",
            "item_name",
            "quantity_supplied",
            "quantity_used",
            "quantity_wasted",
            "wastage_pct",
            "storage_days",
            "temperature_c",
            "unit_cost",
            "cost_loss",
        ]
    )
    for r in records:
        writer.writerow(
            [
                r.record_date.isoformat(),
                r.sector,
                r.item_name,
                r.quantity_supplied,
                r.quantity_used,
                r.quantity_wasted,
                r.wastage_pct,
                r.storage_days,
                r.temperature_c,
                r.unit_cost,
                r.cost_loss,
            ]
        )
    return buf.getvalue()
