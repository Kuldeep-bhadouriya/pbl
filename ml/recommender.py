"""Prediction inference and actionable wastage reduction recommendation engine."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import joblib
import pandas as pd

from ml.features import prepare_features

DEFAULT_MODEL_PATH = Path(__file__).resolve().parent / "saved_model.pkl"

IDEAL_STORAGE_LIMITS = {
    "Food": 3,
    "Retail": 21,
    "Energy": 0,
    "Manufacturing": 14,
}


@lru_cache(maxsize=2)
def load_model(model_path: str = str(DEFAULT_MODEL_PATH)):
    """Load and cache the trained scikit-learn pipeline."""
    path = Path(model_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Trained model not found at {path}. Run `python -m ml.train_model` first."
        )
    return joblib.load(path)


def classify_risk(wastage_pct: float) -> str:
    """Classify wastage percentage into Low, Medium, or High risk."""
    if wastage_pct >= 18.0:
        return "High"
    if wastage_pct >= 10.0:
        return "Medium"
    return "Low"


def generate_recommendations(
    sector: str,
    item_name: str,
    quantity_supplied: float,
    predicted_waste: float,
    wastage_pct: float,
    storage_days: float,
    temperature_c: float,
    unit_cost: float,
) -> list[str]:
    """Generate human-readable, actionable recommendations to minimize wastage."""
    tips: list[str] = []

    if wastage_pct >= 10.0:
        target_reduction = round(predicted_waste * 0.65, 1)
        recommended_order = round(max(0.0, quantity_supplied - target_reduction), 1)
        tips.append(
            f"Reduce next supply batch for {item_name} from {quantity_supplied:.1f} to "
            f"~{recommended_order:.1f} units to cut excess waste."
        )

    storage_limit = IDEAL_STORAGE_LIMITS.get(sector, 14)
    if sector != "Energy" and storage_days > storage_limit:
        tips.append(
            f"Storage duration ({storage_days:.0f} days) exceeds the {sector} guideline "
            f"({storage_limit} days); enforce FIFO stock rotation and smaller, more frequent deliveries."
        )

    if sector == "Food" and temperature_c > 10.0 and "Bakery" not in item_name:
        tips.append(
            f"Storage temperature ({temperature_c:.1f}°C) is elevated for perishable food; "
            "verify cold-chain cooling (2°C–6°C) to prevent early spoilage."
        )
    elif sector == "Energy" and temperature_c > 28.0:
        tips.append(
            f"Ambient temperature ({temperature_c:.1f}°C) increases HVAC/power waste; "
            "enable automated thermostat schedules and off-peak load balancing."
        )
    elif sector == "Manufacturing" and wastage_pct >= 12.0:
        tips.append(
            "Review cutting/batch calibration and reuse scrap material where tolerances allow."
        )

    estimated_loss = predicted_waste * unit_cost
    if estimated_loss > 500:
        tips.append(
            f"Estimated financial loss is {estimated_loss:,.2f}; prioritize weekly variance alerts "
            f"for {item_name}."
        )

    if not tips:
        tips.append(
            f"Utilization for {item_name} is within healthy bounds ({wastage_pct:.1f}% waste). "
            "Maintain current replenishment schedule."
        )

    return tips


def predict_wastage(
    record: dict,
    model_path: Path = DEFAULT_MODEL_PATH,
) -> dict:
    """Predict wastage, cost impact, risk level, and reduction recommendations for one input."""
    quantity_supplied = max(0.0, float(record.get("quantity_supplied", 0.0)))
    storage_days = float(record.get("storage_days", 0.0))
    temperature_c = float(record.get("temperature_c", 22.0))
    unit_cost = max(0.0, float(record.get("unit_cost", 0.0)))
    sector = str(record.get("sector", "Food")).strip()
    item_name = str(record.get("item_name", "Resource")).strip()

    input_df = prepare_features(pd.DataFrame([record]))
    model = load_model(str(model_path))

    raw_pred = float(model.predict(input_df)[0])
    predicted_waste = round(min(max(0.0, raw_pred), quantity_supplied), 2)
    predicted_used = round(max(0.0, quantity_supplied - predicted_waste), 2)
    wastage_pct = round(
        (predicted_waste / quantity_supplied * 100.0) if quantity_supplied > 0 else 0.0,
        2,
    )
    estimated_cost_loss = round(predicted_waste * unit_cost, 2)
    potential_savings = round(estimated_cost_loss * 0.65, 2)
    risk_level = classify_risk(wastage_pct)

    recommendations = generate_recommendations(
        sector=sector,
        item_name=item_name,
        quantity_supplied=quantity_supplied,
        predicted_waste=predicted_waste,
        wastage_pct=wastage_pct,
        storage_days=storage_days,
        temperature_c=temperature_c,
        unit_cost=unit_cost,
    )

    return {
        "sector": sector,
        "item_name": item_name,
        "quantity_supplied": quantity_supplied,
        "predicted_waste": predicted_waste,
        "predicted_used": predicted_used,
        "wastage_pct": wastage_pct,
        "risk_level": risk_level,
        "estimated_cost_loss": estimated_cost_loss,
        "potential_savings": potential_savings,
        "recommendations": recommendations,
    }
