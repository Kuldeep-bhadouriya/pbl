"""Train and compare ML regression models for wastage prediction."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeRegressor

from ml.features import (
    CATEGORICAL_FEATURES,
    NUMERIC_FEATURES,
    TARGET_COLUMN,
    prepare_features,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATA_PATH = BASE_DIR / "data" / "sample_wastage.csv"
MODEL_OUTPUT_PATH = Path(__file__).resolve().parent / "saved_model.pkl"
METRICS_OUTPUT_PATH = Path(__file__).resolve().parent / "model_metrics.json"


def build_preprocessor() -> ColumnTransformer:
    """Create the scikit-learn preprocessing transformer."""
    return ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
            ("num", StandardScaler(), NUMERIC_FEATURES),
        ]
    )


def get_candidate_models() -> dict[str, object]:
    """Return the candidate regression models evaluated for wastage forecasting."""
    return {
        "Linear Regression": LinearRegression(),
        "Decision Tree": DecisionTreeRegressor(max_depth=8, random_state=42),
        "Random Forest": RandomForestRegressor(n_estimators=120, random_state=42),
    }


def train_and_select_model(
    data_path: Path = DEFAULT_DATA_PATH,
    model_path: Path = MODEL_OUTPUT_PATH,
    metrics_path: Path = METRICS_OUTPUT_PATH,
) -> dict:
    """Train all candidate models, evaluate on a test split, and persist the best pipeline."""
    df = pd.read_csv(data_path)
    if TARGET_COLUMN not in df.columns:
        raise ValueError(f"Dataset must contain target column '{TARGET_COLUMN}'.")

    df = df.dropna(subset=[TARGET_COLUMN]).reset_index(drop=True)
    X = prepare_features(df)
    y = pd.to_numeric(df[TARGET_COLUMN], errors="coerce").fillna(0.0)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    results = {}
    best_name = None
    best_r2 = -float("inf")
    best_pipeline = None

    for name, estimator in get_candidate_models().items():
        pipeline = Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                ("regressor", estimator),
            ]
        )
        pipeline.fit(X_train, y_train)
        preds = np.clip(pipeline.predict(X_test), 0.0, None)

        mae = float(mean_absolute_error(y_test, preds))
        rmse = float(np.sqrt(mean_squared_error(y_test, preds)))
        r2 = float(r2_score(y_test, preds))

        results[name] = {
            "mae": round(mae, 3),
            "rmse": round(rmse, 3),
            "r2": round(r2, 4),
        }

        if r2 > best_r2:
            best_r2 = r2
            best_name = name
            best_pipeline = pipeline

    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_pipeline, model_path)

    summary = {
        "best_model": best_name,
        "dataset_rows": int(len(df)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "models": results,
    }
    metrics_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train wastage prediction models.")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_PATH)
    args = parser.parse_args()

    report = train_and_select_model(data_path=args.data)
    print(json.dumps(report, indent=2))
