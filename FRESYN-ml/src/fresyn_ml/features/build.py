"""Feature table for module B: one row per (product, target day).

Groups follow docs/03-Ky-thuat/Mo-dun-B-Du-bao-nhu-cau.md, mục 4. Time rule: every
column for target day T uses only days before T, except the calendar, which is known
in advance. Each product's days are laid on a full calendar and history columns are
shifted by at least one day, so a missing day stays NaN instead of being skipped over.

The CSV 0.1 contract has no promotion, holiday or category columns, so the calendar
group is weekday only, ``promo_planned`` is 0 (tomorrow's promotion is assumed
absent, Pipeline học máy, mục 11) and the product group is the product code.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import yaml

from fresyn_ml.data.working import DATA_CONFIG, load_selling_hours

KEYS = ["product_code", "date"]
IMPLEMENTED = (
    "lag_1",
    "lag_7",
    "mean_7",
    "mean_14",
    "label_days_14",
    "day_of_week",
    "is_weekend",
    "promo_planned",
    "product",
    "stockout_hours_lag_1",
    "stockout_rate_7",
)


@dataclass(frozen=True)
class FeatureConfig:
    columns: tuple[str, ...]
    min_labels: dict[str, int]


def load_feature_config(path: Path = DATA_CONFIG.parent / "model.yaml") -> FeatureConfig:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))["features"]
    config = FeatureConfig(tuple(raw["columns"]), {k: int(v) for k, v in raw["min_labels"].items()})
    unknown = set(config.columns) - set(IMPLEMENTED)
    if unknown or len(set(config.columns)) != len(config.columns):
        raise ValueError(f"feature columns must be unique and implemented; unknown: {sorted(unknown)}")
    if not 1 <= config.min_labels["mean_7"] <= 7 or not 1 <= config.min_labels["mean_14"] <= 14:
        raise ValueError("min_labels must fit inside their windows")
    return config


def demand_labels(recovered: pd.DataFrame) -> pd.DataFrame:
    """``product_code, date, label``: recovered demand, or observed sales when the stock-out
    signal is unknown. Censored days that could not be recovered are left out."""
    unknown = recovered["is_censored"].isna()
    label = recovered["recovered_qty"].astype("Float64").where(~unknown, recovered["observed_qty"])
    labels = recovered[KEYS].assign(label=label.astype(float))
    return labels[labels["label"].notna()].reset_index(drop=True)


def build_features(
    recovered: pd.DataFrame,
    hourly: pd.DataFrame,
    config: FeatureConfig,
    selling_hours: tuple[int, int] | None = None,
) -> pd.DataFrame:
    """``product_code, date`` and ``config.columns`` in order; ``date`` is the target day.

    ``recovered`` is module A's output. Rows run from each product's first day to the
    day after the last day in the data (tomorrow). History columns are NaN, not
    invented, when the days they need are missing or unlabelled:

    * ``lag_1``, ``lag_7``: label of T-1 and T-7.
    * ``mean_7``, ``mean_14``: mean label over T-7..T-1 and T-14..T-1, NaN with fewer
      than ``min_labels`` labelled days. ``label_days_14``: labelled days in T-14..T-1.
    * ``stockout_hours_lag_1``: stocked-out selling hours on T-1 (0 if in stock, NaN
      if any selling-hour flag is missing). ``stockout_rate_7``: share of days with
      a stock-out among days of T-7..T-1 whose status is known.
    * ``day_of_week`` (Monday 0), ``is_weekend``, ``promo_planned`` (0), ``product``
      (categorical code, categories sorted).
    """
    start, end = selling_hours or load_selling_hours()
    window = hourly[hourly["hour"].between(start, end)]
    out_hours = window["is_stockout"].eq(True).fillna(False).groupby([window["product_code"], window["date"]]).sum()
    known_hours = window["hour"].where(window["is_stockout"].notna()).groupby(
        [window["product_code"], window["date"]]).nunique()
    out_hours = out_hours.where(known_hours.eq(end - start + 1))
    day = recovered[KEYS + ["is_censored"]].copy()
    counts = pd.MultiIndex.from_frame(day[KEYS]).map(out_hours.to_dict().get)
    censored = day["is_censored"]
    day["stockout_hours"] = pd.Series(counts, index=day.index, dtype="float64").where(censored.eq(True), 0.0)
    day.loc[censored.isna(), "stockout_hours"] = float("nan")
    day["censored"] = censored.astype("Float64").astype(float)
    day = day.merge(demand_labels(recovered), on=KEYS, how="left")

    last = recovered["date"].max() + pd.Timedelta(days=1)
    parts = []
    for product, rows in day.groupby("product_code", sort=True):
        calendar = pd.date_range(rows["date"].min(), last, freq="D")
        days = rows.set_index("date").reindex(calendar)
        before = days.shift(1)  # row T holds day T-1
        label = before["label"]
        parts.append(
            pd.DataFrame(
                {
                    "product_code": product,
                    "date": calendar,
                    "lag_1": label.to_numpy(),
                    "lag_7": days["label"].shift(7).to_numpy(),
                    "mean_7": label.rolling(7, min_periods=config.min_labels["mean_7"]).mean().to_numpy(),
                    "mean_14": label.rolling(14, min_periods=config.min_labels["mean_14"]).mean().to_numpy(),
                    "label_days_14": label.notna().astype(float).rolling(14, min_periods=1).sum().to_numpy(),
                    "stockout_hours_lag_1": before["stockout_hours"].to_numpy(),
                    "stockout_rate_7": before["censored"].rolling(7, min_periods=1).mean().to_numpy(),
                }
            )
        )
    features = pd.concat(parts, ignore_index=True)
    features["day_of_week"] = features["date"].dt.day_of_week.astype("int64")
    features["is_weekend"] = (features["day_of_week"] >= 5).astype("int64")
    features["promo_planned"] = 0
    features["product"] = pd.Categorical(features["product_code"], categories=sorted(day["product_code"].unique()))
    return features[KEYS + list(config.columns)]
