"""Generate a realistic sample dataset for the AI-Driven Wastage Reduction Model."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
import numpy as np
import pandas as pd

SECTOR_ITEMS = {
    "Food": [
        ("Fresh Vegetables", 45.0, 3, 6.0, 0.14),
        ("Dairy Products", 60.0, 2, 4.0, 0.11),
        ("Bakery Items", 35.0, 1, 22.0, 0.16),
    ],
    "Retail": [
        ("Packaged Snacks", 25.0, 18, 24.0, 0.05),
        ("Apparel Stock", 450.0, 25, 23.0, 0.04),
        ("Personal Care", 120.0, 20, 24.0, 0.03),
    ],
    "Energy": [
        ("HVAC Electricity (kWh)", 9.0, 0, 28.0, 0.12),
        ("Lighting Power (kWh)", 8.0, 0, 25.0, 0.10),
    ],
    "Manufacturing": [
        ("Raw Steel Sheets", 300.0, 14, 26.0, 0.07),
        ("Packaging Film", 85.0, 10, 24.0, 0.09),
    ],
}


def generate_dataset(num_rows: int = 800, seed: int = 42) -> pd.DataFrame:
    """Create synthetic resource consumption and wastage records across sectors."""
    rng = np.random.default_rng(seed)
    start_date = date(2026, 1, 1)
    sectors = list(SECTOR_ITEMS.keys())
    rows = []

    for i in range(num_rows):
        record_date = start_date + timedelta(days=int(rng.integers(0, 300)))
        sector = sectors[i % len(sectors)]
        item_name, base_cost, typical_storage, ideal_temp, base_waste_rate = SECTOR_ITEMS[
            sector
        ][int(rng.integers(0, len(SECTOR_ITEMS[sector])))]

        quantity_supplied = float(np.round(rng.uniform(80, 600), 1))
        storage_days = (
            0
            if sector == "Energy"
            else int(max(1, typical_storage + rng.integers(-1, 8)))
        )
        temperature_c = float(np.round(ideal_temp + rng.normal(0, 4.5), 1))
        unit_cost = float(np.round(base_cost * rng.uniform(0.9, 1.15), 2))

        # Wastage rises with excess supply, longer storage, temperature drift, and weekends for Food.
        supply_pressure = max(0.0, (quantity_supplied - 320.0) / 1500.0)
        storage_penalty = 0.015 * max(0, storage_days - typical_storage)
        temp_penalty = 0.008 * max(0.0, abs(temperature_c - ideal_temp) - 2.0)
        weekend_factor = 0.03 if (sector == "Food" and record_date.weekday() >= 5) else 0.0
        noise = float(rng.normal(0, 0.015))

        waste_rate = np.clip(
            base_waste_rate + supply_pressure + storage_penalty + temp_penalty + weekend_factor + noise,
            0.01,
            0.55,
        )
        quantity_wasted = float(np.round(quantity_supplied * waste_rate, 2))
        quantity_used = float(np.round(quantity_supplied - quantity_wasted, 2))

        rows.append(
            {
                "date": record_date.isoformat(),
                "sector": sector,
                "item_name": item_name,
                "quantity_supplied": quantity_supplied,
                "quantity_used": quantity_used,
                "quantity_wasted": quantity_wasted,
                "storage_days": storage_days,
                "temperature_c": temperature_c,
                "unit_cost": unit_cost,
            }
        )

    df = pd.DataFrame(rows).sort_values("date").reset_index(drop=True)
    return df


if __name__ == "__main__":
    output_path = Path(__file__).resolve().parent / "sample_wastage.csv"
    df = generate_dataset()
    df.to_csv(output_path, index=False)
    print(f"Generated {len(df)} rows at {output_path}")
