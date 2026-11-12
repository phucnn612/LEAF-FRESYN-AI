"""Module A, method 3.1: recover daily demand from the hourly buying profile.

``recovered = sales outside the selling window
             + sales in in-stock selling hours / profile share of those hours``,
then at least the observed quantity. See docs/03-Ky-thuat/Mo-dun-A-Phuc-hoi-nhu-cau.md.

Time rule (mục 5): the profile used for day D is pooled from days strictly before D
that were in stock all selling hours. It is built with exclusive running sums, so
adding or removing data from D on cannot change the result for any day before D.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from fresyn_ml.data.working import DATA_CONFIG, load_selling_hours
from fresyn_ml.evaluation.metrics import IN_STOCK, STOCKOUT, stock_status

RESULT_COLUMNS = ["product_code", "date", "observed_qty", "recovered_qty", "is_censored", "method", "warnings"]

# Method codes (ML owns this catalogue, see Data Contract).
OBSERVED = "observed"  # in stock all selling hours: nothing to recover
OWN_PROFILE = "hourly_profile"
SHARED_PROFILE = "hourly_profile_shared"
NOT_RECOVERED = "not_recovered"

# Warning codes from the Data Contract.
W_SHARED = "shared_profile"
W_UNRECOVERABLE = "unrecoverable_day"
W_NO_SIGNAL = "missing_stockout_signal"
W_NO_HOURLY_SALES = "missing_hourly_sales"


@dataclass(frozen=True)
class RecoveryConfig:
    min_available_share: float
    min_profile_days: int


def load_recovery_config(path: Path = DATA_CONFIG.parent / "model.yaml") -> RecoveryConfig:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))["recovery"]
    config = RecoveryConfig(float(raw["min_available_share"]), int(raw["min_profile_days"]))
    if not 0 < config.min_available_share <= 1 or config.min_profile_days < 1:
        raise ValueError("need 0 < min_available_share <= 1 and min_profile_days >= 1")
    return config


def recover_demand(
    daily: pd.DataFrame,
    hourly: pd.DataFrame,
    config: RecoveryConfig,
    selling_hours: tuple[int, int] | None = None,
) -> pd.DataFrame:
    """One row per ``daily`` row with the Data Contract "Kết quả A" columns.

    ``warnings`` is a list of codes per row, ``[]`` when there is none.

    * In stock all selling hours: ``is_censored=False``, recovered = observed.
    * No stock-out flagged but some selling-hour flag unknown or missing:
      ``is_censored=<NA>``, recovered None, ``missing_stockout_signal``.
    * Stock-out flagged: ``is_censored=True``; recovered from the product's own
      profile, or the store profile (``shared_profile``) when the product has fewer
      than ``min_profile_days`` earlier in-stock days. None with
      ``missing_hourly_sales`` when hourly sales are absent, or ``unrecoverable_day``
      when no profile exists or the in-stock hours hold less than ``min_available_share``.

    Hours flagged unknown on a stock-out day count as not in stock, so their sales only
    enter through the ``recovered >= observed`` floor.
    """
    start, end = selling_hours or load_selling_hours()
    window = list(range(start, end + 1))
    if daily.duplicated(["product_code", "date"]).any():
        raise ValueError("daily must have one row per product_code and date")

    daily = daily.sort_values(["product_code", "date"], ignore_index=True)
    keys = pd.MultiIndex.from_frame(daily[["product_code", "date"]])
    sales = _wide(hourly, "sale_qty", keys).astype(float).to_numpy()
    # True only where the hour is known in stock; unknown or missing is False.
    clear = _wide(hourly, "is_stockout", keys).eq(False).fillna(False).to_numpy(dtype=bool)
    status = stock_status(daily, hourly, (start, end)).to_numpy()

    has_sales = ~np.isnan(sales).any(axis=1)
    in_window = sales[:, window]
    profile_day = (status == IN_STOCK) & has_sales
    contribution = np.where(profile_day[:, None], in_window, 0.0)

    # Exclusive running sums: day D sees only earlier days.
    by_product = pd.DataFrame(contribution).groupby(daily["product_code"].to_numpy())
    own_sum = by_product.cumsum().to_numpy() - contribution
    own_days = pd.Series(profile_day.astype(int)).groupby(daily["product_code"].to_numpy()).cumsum().to_numpy() - profile_day
    per_date = pd.DataFrame(contribution).groupby(daily["date"].to_numpy()).sum().sort_index()
    store_before = per_date.cumsum().shift(1, fill_value=0.0)
    store_sum = store_before.loc[daily["date"].to_numpy()].to_numpy()

    observed = daily["sale_qty"].to_numpy(dtype=float)
    recovered = np.full(len(daily), np.nan)
    censored = pd.array([pd.NA] * len(daily), dtype="boolean")
    method = np.full(len(daily), NOT_RECOVERED, dtype=object)
    warnings: list[list[str]] = [[] for _ in range(len(daily))]

    for row in range(len(daily)):
        if status[row] == IN_STOCK:
            recovered[row], censored[row], method[row] = observed[row], False, OBSERVED
            continue
        if status[row] != STOCKOUT:
            warnings[row] = [W_NO_SIGNAL]
            continue
        censored[row] = True
        if not has_sales[row]:
            warnings[row] = [W_NO_HOURLY_SALES]
            continue
        profile, row_method = None, OWN_PROFILE
        if own_days[row] >= config.min_profile_days and own_sum[row].sum() > 0:
            profile = own_sum[row]
        elif store_sum[row].sum() > 0:
            profile, row_method = store_sum[row], SHARED_PROFILE
        if profile is None:
            warnings[row] = [W_UNRECOVERABLE]
            continue
        available = clear[row, window]
        share = profile[available].sum() / profile.sum()
        if share < config.min_available_share:
            warnings[row] = [W_UNRECOVERABLE]
            continue
        outside = np.delete(sales[row], window).sum()
        estimate = outside + in_window[row][available].sum() / share
        recovered[row] = max(observed[row], estimate)
        method[row] = row_method
        warnings[row] = [W_SHARED] if row_method == SHARED_PROFILE else []

    return pd.DataFrame(
        {
            "product_code": daily["product_code"],
            "date": daily["date"],
            "observed_qty": observed,
            "recovered_qty": pd.array(np.where(np.isnan(recovered), None, recovered), dtype="Float64"),
            "is_censored": censored,
            "method": method,
            "warnings": warnings,
        }
    )[RESULT_COLUMNS]


def _wide(hourly: pd.DataFrame, column: str, keys: pd.MultiIndex) -> pd.DataFrame:
    """One row per key and one column per hour 0-23; missing cells are NA."""
    table = hourly.pivot(index=["product_code", "date"], columns="hour", values=column)
    return table.reindex(index=keys, columns=range(24))
