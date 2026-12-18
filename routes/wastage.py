"""Flask routes for CSV upload, manual logging, AI predictions, and reports."""

from __future__ import annotations

from datetime import date
import json
from flask import (
    Blueprint,
    Response,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required

from auth.decorators import role_required
from ml.recommender import predict_wastage
from models.db_models import PredictionHistory, WastageRecord, db
from services.wastage_service import (
    build_wastage_record,
    compute_summary_analytics,
    export_records_csv,
    ingest_csv_file,
)

wastage_bp = Blueprint("wastage", __name__)

SECTORS = ["Food", "Retail", "Energy", "Manufacturing"]


def _save_prediction(payload: dict, result: dict, user_id: int | None) -> PredictionHistory:
    """Persist a prediction result into PredictionHistory."""
    entry = PredictionHistory(
        user_id=user_id,
        sector=result["sector"],
        item_name=result["item_name"],
        quantity_supplied=result["quantity_supplied"],
        storage_days=float(payload.get("storage_days", 0.0)),
        temperature_c=float(payload.get("temperature_c", 22.0)),
        unit_cost=float(payload.get("unit_cost", 0.0)),
        predicted_waste=result["predicted_waste"],
        wastage_pct=result["wastage_pct"],
        risk_level=result["risk_level"],
        estimated_cost_loss=result["estimated_cost_loss"],
        potential_savings=result["potential_savings"],
        recommendations_json=json.dumps(result["recommendations"]),
    )
    db.session.add(entry)
    db.session.commit()
    return entry


@wastage_bp.route("/upload", methods=["GET", "POST"])
@role_required("admin", "user")
def upload_data():
    """Upload bulk CSV records or log a single wastage record manually."""
    if request.method == "POST":
        mode = request.form.get("mode", "csv")

        if mode == "manual":
            try:
                supplied = float(request.form.get("quantity_supplied", 0))
                used = float(request.form.get("quantity_used", 0))
                wasted = request.form.get("quantity_wasted")
                wasted_val = float(wasted) if wasted not in (None, "") else max(0.0, supplied - used)

                record = build_wastage_record(
                    {
                        "date": request.form.get("date") or date.today().isoformat(),
                        "sector": request.form.get("sector", ""),
                        "item_name": request.form.get("item_name", ""),
                        "quantity_supplied": supplied,
                        "quantity_used": used,
                        "quantity_wasted": wasted_val,
                        "storage_days": request.form.get("storage_days", 0),
                        "temperature_c": request.form.get("temperature_c", 22.0),
                        "unit_cost": request.form.get("unit_cost", 0.0),
                    },
                    user_id=current_user.id,
                )
                db.session.add(record)
                db.session.commit()
                flash("Wastage record logged successfully.", "success")
                return redirect(url_for("wastage.upload_data"))
            except (ValueError, TypeError) as exc:
                flash(f"Could not save record: {exc}", "danger")
                return render_template("upload.html", sectors=SECTORS, today=date.today().isoformat()), 400

        uploaded = request.files.get("file")
        if not uploaded or not uploaded.filename:
            flash("Please select a CSV file to upload.", "warning")
            return render_template("upload.html", sectors=SECTORS, today=date.today().isoformat()), 400

        try:
            inserted = ingest_csv_file(uploaded.stream, user_id=current_user.id)
            flash(f"Successfully imported {inserted} records from {uploaded.filename}.", "success")
            return redirect(url_for("dashboard"))
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("upload.html", sectors=SECTORS, today=date.today().isoformat()), 400

    return render_template("upload.html", sectors=SECTORS, today=date.today().isoformat())


@wastage_bp.route("/download-template")
@login_required
def download_template():
    """Download a sample CSV template matching the expected ingestion schema."""
    sample = (
        "date,sector,item_name,quantity_supplied,quantity_used,quantity_wasted,storage_days,temperature_c,unit_cost\n"
        "2026-12-01,Food,Fresh Vegetables,300,255,45,4,8.5,45.0\n"
        "2026-12-01,Retail,Packaged Snacks,420,400,20,14,23.0,25.0\n"
    )
    return Response(
        sample,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=wastage_template.csv"},
    )


@wastage_bp.route("/predict", methods=["GET", "POST"])
@role_required("admin", "user")
def predict_page():
    """Interactive AI wastage prediction and recommendation page."""
    result = None
    form_data = {
        "date": date.today().isoformat(),
        "sector": "Food",
        "item_name": "Fresh Vegetables",
        "quantity_supplied": "400",
        "storage_days": "4",
        "temperature_c": "10.0",
        "unit_cost": "45.0",
    }

    if request.method == "POST":
        form_data = {k: request.form.get(k, v) for k, v in form_data.items()}
        try:
            payload = {
                "date": form_data["date"],
                "sector": form_data["sector"],
                "item_name": form_data["item_name"],
                "quantity_supplied": float(form_data["quantity_supplied"]),
                "storage_days": float(form_data["storage_days"]),
                "temperature_c": float(form_data["temperature_c"]),
                "unit_cost": float(form_data["unit_cost"]),
            }
            if payload["quantity_supplied"] <= 0:
                raise ValueError("Quantity supplied must be greater than 0.")
            result = predict_wastage(payload)
            _save_prediction(payload, result, user_id=current_user.id)
        except (ValueError, TypeError) as exc:
            flash(f"Invalid prediction input: {exc}", "danger")
            return render_template("predict.html", sectors=SECTORS, form_data=form_data, result=None), 400

    return render_template("predict.html", sectors=SECTORS, form_data=form_data, result=result)


@wastage_bp.route("/api/predict", methods=["POST"])
@role_required("admin", "user")
def api_predict():
    """JSON API endpoint for AI wastage prediction and recommendations."""
    payload = request.get_json(silent=True) or {}
    required = ("sector", "item_name", "quantity_supplied")
    missing = [field for field in required if field not in payload or payload[field] in (None, "")]
    if missing:
        return jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 400

    try:
        quantity_supplied = float(payload["quantity_supplied"])
        if quantity_supplied <= 0:
            return jsonify({"error": "quantity_supplied must be greater than 0."}), 400
        normalized = {
            "date": payload.get("date", date.today().isoformat()),
            "sector": str(payload["sector"]).strip(),
            "item_name": str(payload["item_name"]).strip(),
            "quantity_supplied": quantity_supplied,
            "storage_days": float(payload.get("storage_days", 0)),
            "temperature_c": float(payload.get("temperature_c", 22.0)),
            "unit_cost": float(payload.get("unit_cost", 0.0)),
        }
        result = predict_wastage(normalized)
        _save_prediction(normalized, result, user_id=current_user.id)
        return jsonify({"prediction": result}), 200
    except (ValueError, TypeError) as exc:
        return jsonify({"error": str(exc)}), 400


@wastage_bp.route("/api/summary")
@login_required
def api_summary():
    """Return aggregated KPIs, trend series, and sector breakdown as JSON."""
    sector = request.args.get("sector")
    days = request.args.get("days", type=int)
    return jsonify(compute_summary_analytics(sector=sector, days=days)), 200


@wastage_bp.route("/reports")
@login_required
def reports_page():
    """Display historical wastage records and AI prediction logs with filters."""
    sector = request.args.get("sector", "All")
    query = WastageRecord.query
    if sector and sector.lower() != "all":
        query = query.filter(WastageRecord.sector == sector)

    records = query.order_by(WastageRecord.record_date.desc()).limit(50).all()
    predictions = PredictionHistory.query.order_by(PredictionHistory.created_at.desc()).limit(20).all()

    return render_template(
        "reports.html",
        sectors=["All", *SECTORS],
        selected_sector=sector,
        records=records,
        predictions=predictions,
    )


@wastage_bp.route("/export/csv")
@login_required
def export_csv():
    """Export filtered wastage records as a downloadable CSV file."""
    sector = request.args.get("sector", "All")
    csv_text = export_records_csv(sector=sector)
    filename = f"wastage_report_{sector.lower()}.csv"
    return Response(
        csv_text,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
