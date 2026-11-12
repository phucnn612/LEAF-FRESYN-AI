"""Small synthetic CSV 0.1 tables shared by tests (no real store data).

Quantities have one decimal, so hourly sums equal the daily value exactly.
"""

import numpy as np
import pandas as pd

from fresyn_ml.data.validation import HOUR_SALE, HOUR_STOCKOUT

HOURS_OPEN = range(6, 22)


def make_csv_frame(days: int = 30, seed: int = 0, with_hourly: bool = True) -> pd.DataFrame:
    """Return a string table (as ``read_csv(dtype=str, keep_default_na=False)`` gives).

    Products: ``FULL`` never stocks out; ``OUT`` stocks out from hour 14 on every
    fifth day, selling nothing after; ``BLIND`` has empty flags (unknown) every
    third day. With ``with_hourly=False`` only the four required columns exist.
    """
    rng = np.random.default_rng(seed)
    rows = []
    for product in ("FULL", "OUT", "BLIND"):
        for day, date in enumerate(pd.date_range("2026-01-01", periods=days).strftime("%Y-%m-%d")):
            tenths = np.zeros(24, dtype=int)
            tenths[list(HOURS_OPEN)] = rng.integers(1, 40, size=len(HOURS_OPEN))
            flags = [""] * 24
            for hour in HOURS_OPEN:
                flags[hour] = "0"
            if product == "OUT" and day % 5 == 4:
                for hour in range(14, 22):
                    flags[hour] = "1"
                    tenths[hour] = 0
            if product == "BLIND" and day % 3 == 2:
                flags = [""] * 24
            row = {
                "product_code": product,
                "date": date,
                "sale_qty": f"{tenths.sum() / 10:.1f}",
                "quantity_unit": "kg",
            }
            row.update({column: f"{tenth / 10:.1f}" for column, tenth in zip(HOUR_SALE, tenths)})
            row.update(dict(zip(HOUR_STOCKOUT, flags)))
            rows.append(row)
    frame = pd.DataFrame(rows)
    if not with_hourly:
        frame = frame[["product_code", "date", "sale_qty", "quantity_unit"]]
    return frame
