"""Unit tests for the Phase 1 ML training and recommendation pipeline."""

from __future__ import annotations

import json
from pathlib import Path
from data.generate_sample_data import generate_dataset
from ml.recommender import load_model, predict_wastage
from ml.train_model import train_and_select_model


def test_training_and_prediction_pipeline(tmp_path: Path):
    data_path = tmp_path / "sample.csv"
    model_path = tmp_path / "model.pkl"
    metrics_path = tmp_path / "metrics.json"

    df = generate_dataset(num_rows=300, seed=7)
    df.to_csv(data_path, index=False)

    summary = train_and_select_model(
        data_path=data_path,
        model_path=model_path,
        metrics_path=metrics_path,
    )

    assert model_path.exists()
    assert metrics_path.exists()
    saved_metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    assert saved_metrics["best_model"] in {
        "Linear Regression",
        "Decision Tree",
        "Random Forest",
    }
    assert saved_metrics["models"][saved_metrics["best_model"]]["r2"] > 0.7

    load_model.cache_clear()
    result = predict_wastage(
        {
            "date": "2026-11-15",
            "sector": "Food",
            "item_name": "Fresh Vegetables",
            "quantity_supplied": 500,
            "storage_days": 7,
            "temperature_c": 15.0,
            "unit_cost": 45.0,
        },
        model_path=model_path,
    )

    assert 0.0 <= result["predicted_waste"] <= 500.0
    assert result["risk_level"] in {"Low", "Medium", "High"}
    assert result["estimated_cost_loss"] >= 0.0
    assert len(result["recommendations"]) >= 1
