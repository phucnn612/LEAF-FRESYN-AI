"""Simulated stock-outs on days known in stock, to measure module A against an answer.

See docs/04-Thuc-nghiem/Ke-hoach-danh-gia.md and Mô-đun A, mục 6. Results can be
optimistic: real stock-out days may have different demand from ordinary days.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from fresyn_ml.data.working import load_selling_hours

from .metrics import IN_STOCK, stock_status

TRUTH_COLUMNS = ["product_code", "date", "cut_hour", "true_qty", "observed_qty"]


def simulate_stockouts(
    daily: pd.DataFrame,
    hourly: pd.DataFrame,
    seed: int,
    n_days: int | None = None,
    selling_hours: tuple[int, int] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Pretend chosen in-stock days ran out at a random hour; return ``(daily, hourly, truth)``.

    Candidates are days in stock all selling hours with hourly sales for all 24 hours.
    ``n_days`` of them (all when None) are drawn with ``seed``. For each, a cut hour
    ``h`` is drawn in ``start+1 .. end`` so at least one selling hour is observed and
    one is hidden. Sales from ``h`` to 23 become 0, flags for selling hours from ``h``
    become stocked out, and the daily sale becomes the observed total. ``truth`` keeps
    ``true_qty`` (the original daily sale) and ``observed_qty``. Inputs are not changed.
    """
    start, end = selling_hours or load_selling_hours()
    if end <= start:
        raise ValueError("the selling window needs at least two hours to simulate a cut")
    daily = daily.reset_index(drop=True)
    candidates = daily[stock_status(daily, hourly, (start, end)).eq(IN_STOCK).to_numpy()]
    sales_known = hourly["sale_qty"].notna().groupby([hourly["product_code"], hourly["date"]]).sum().eq(24)
    keys = pd.MultiIndex.from_frame(candidates[["product_code", "date"]])
    candidates = candidates[keys.isin(sales_known[sales_known].index)]

    count = len(candidates) if n_days is None else n_days
    if not 0 <= count <= len(candidates):
        raise ValueError(f"n_days must be between 0 and {len(candidates)} candidate days, got {n_days}")
    rng = np.random.default_rng(seed)
    chosen = candidates.iloc[np.sort(rng.choice(len(candidates), size=count, replace=False))]
    cuts = pd.DataFrame(
        {
            "product_code": chosen["product_code"].to_numpy(),
            "date": chosen["date"].to_numpy(),
            "cut_hour": rng.integers(start + 1, end + 1, size=count),
        }
    )

    hourly_sim = hourly.merge(cuts, on=["product_code", "date"], how="left")
    after_cut = hourly_sim["cut_hour"].notna() & (hourly_sim["hour"] >= hourly_sim["cut_hour"])
    hourly_sim.loc[after_cut, "sale_qty"] = 0.0
    hourly_sim.loc[after_cut & hourly_sim["hour"].between(start, end), "is_stockout"] = True
    hourly_sim = hourly_sim.drop(columns="cut_hour")[hourly.columns]

    observed = (
        hourly_sim.merge(cuts[["product_code", "date"]], on=["product_code", "date"])
        .groupby(["product_code", "date"], as_index=False)["sale_qty"]
        .sum()
        .rename(columns={"sale_qty": "observed_qty"})
    )
    truth = cuts.merge(chosen[["product_code", "date", "sale_qty"]], on=["product_code", "date"])
    truth = truth.rename(columns={"sale_qty": "true_qty"}).merge(observed, on=["product_code", "date"])
    truth["cut_hour"] = truth["cut_hour"].astype("int64")

    daily_sim = daily.merge(observed, on=["product_code", "date"], how="left")
    daily_sim["sale_qty"] = daily_sim["observed_qty"].fillna(daily_sim["sale_qty"])
    daily_sim = daily_sim.drop(columns="observed_qty")[daily.columns]
    return daily_sim, hourly_sim, truth[TRUTH_COLUMNS].sort_values(["product_code", "date"], ignore_index=True)
