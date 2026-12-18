"""Shared feature engineering helpers for training and inference."""

from __future__ import annotations

import pandas as pd

CATEGORICAL_FEATURES = ["sector", "item_name", "day_of_week"]
NUMERIC_FEATURES = ["quantity_supplied", "storage_days", "temperature_c", "unit_cost"]
FEATURE_COLUMNS = CATEGORICAL_FEATURES + NUMERIC_FEATURES
TARGET_COLUMN = "quantity_wasted"


def prepare_features(df: pd.DataFrame) -> pd.DataFrame:
    """Validate and transform raw wastage records into model-ready feature columns."""
    data = df.copy()

    if "day_of_week" not in data.columns:
        if "date" in data.columns:
            parsed_dates = pd.to_datetime(data["date"], errors="coerce")
            data["day_of_week"] = parsed_dates.dt.day_name().fillna("Monday")
        else:
            data["day_of_week"] = "Monday"

    for col in CATEGORICAL_FEATURES:
        data[col] = data[col].astype(str).str.strip()

    for col in NUMERIC_FEATURES:
        data[col] = pd.to_numeric(data[col], errors="coerce").fillna(0.0)

    return data[FEATURE_COLUMNS]
