"""Map the research dataset to the proposed single-store CSV contract."""

from __future__ import annotations

import pandas as pd


def freshretailnet_to_csv(frame: pd.DataFrame) -> pd.DataFrame:
    """Preserve normalized units and both source hourly vectors."""
    output = pd.DataFrame({
        "product_code": [f"frn:{store}:{product}" for store, product in zip(frame.store_id, frame.product_id)],
        "date": pd.to_datetime(frame.dt).dt.strftime("%Y-%m-%d"),
        "sale_qty": frame.sale_amount,
        "quantity_unit": "normalized",
    })
    for hour in range(24):
        output[f"hour_sale_{hour:02d}"] = [values[hour] for values in frame.hours_sale]
    for hour in range(24):
        output[f"hour_stockout_{hour:02d}"] = [values[hour] for values in frame.hours_stock_status]
    return output
