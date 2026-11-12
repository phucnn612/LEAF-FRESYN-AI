"""Rolling backtest of the 7-day moving average with error-based quantiles.

Time rule (docs/03-Ky-thuat/Pipeline-hoc-may.md, mục 4): the forecast for day T is
built by ``forecast_for_day``, which first cuts every input to days before T. The
point forecast ``p(d)`` behind each past error ``e(d) = sale(d) - p(d)`` only uses
days before d, and errors only come from days known in stock all selling hours.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd
import yaml

from fresyn_ml.data.working import DATA_CONFIG
from fresyn_ml.decision import recommend
from fresyn_ml.forecast import moving_average

from .cost import simulated_cost
from .metrics import IN_STOCK, bias, mae, stock_status, wape

CONFIGS = DATA_CONFIG.parent
PointForecast = Callable[[pd.DataFrame], pd.DataFrame]
MISSING_POINT = "missing_point_forecast"
TOO_FEW_ERRORS = "insufficient_error_days"
NO_HISTORY = "no_history"


@dataclass(frozen=True)
class BaselineConfig:
    window_days: int
    min_error_days: int
    quantile_levels: tuple[float, ...]


def load_baseline_config(path: Path = CONFIGS / "model.yaml") -> BaselineConfig:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))["baseline"]
    levels = tuple(float(level) for level in raw["quantile_levels"])
    if not levels or any(not 0 < level < 1 for level in levels) or list(levels) != sorted(set(levels)):
        raise ValueError("quantile_levels must be strictly increasing inside (0, 1)")
    if any(round(level, 6) != level for level in levels):
        raise ValueError("quantile_levels may have at most 6 decimals")
    return BaselineConfig(int(raw["window_days"]), int(raw["min_error_days"]), levels)


def load_cost_scenarios(path: Path = CONFIGS / "cost.yaml") -> list[dict[str, object]]:
    return list(yaml.safe_load(path.read_text(encoding="utf-8"))["scenarios"])


def level_column(level: float) -> str:
    """Wide column name for a level, exact to the 6 decimals a level may have: ``q0.1``, ``q0.125``."""
    return "q" + f"{level:.6f}".rstrip("0")


def forecast_for_day(
    daily: pd.DataFrame,
    hourly: pd.DataFrame,
    target: pd.Timestamp,
    config: BaselineConfig,
    selling_hours: tuple[int, int] | None = None,
    point: PointForecast | None = None,
) -> pd.DataFrame:
    """Quantile forecast for ``target`` per product, from data strictly before it.

    ``point`` maps the past ``daily`` rows to ``product_code, date, point``; the default
    is the ``window_days`` moving average. It only ever receives days before ``target``.

    Columns: ``product_code, target_date, point, error_days, reason`` and one
    ``q0.10``-style column per level. Quantiles are NaN and ``reason`` is set when the
    point forecast is missing or fewer than ``min_error_days`` errors exist.
    """
    target = pd.Timestamp(target)
    past = daily[daily["date"] < target].reset_index(drop=True)
    past_hourly = hourly[hourly["date"] < target]

    all_points = point(past) if point else moving_average(past, config.window_days)
    history = past.merge(all_points, on=["product_code", "date"], how="left")
    history["status"] = stock_status(past, past_hourly, selling_hours).to_numpy()
    usable = history[(history["status"] == IN_STOCK) & history["point"].notna()]
    errors = (usable["sale_qty"] - usable["point"]).groupby(usable["product_code"])

    points = all_points[all_points["date"] == target].set_index("product_code")["point"]
    rows = []
    for product in sorted(past["product_code"].unique()):
        point = float(points.get(product, np.nan))
        sample = errors.get_group(product).to_numpy() if product in errors.groups else np.array([])
        row = {"product_code": product, "target_date": target, "point": point, "error_days": len(sample)}
        if np.isnan(point):
            row["reason"] = MISSING_POINT
        elif len(sample) < config.min_error_days:
            row["reason"] = TOO_FEW_ERRORS
        else:
            row["reason"] = None
            offsets = np.quantile(sample, config.quantile_levels)
            row.update({level_column(l): max(0.0, point + o) for l, o in zip(config.quantile_levels, offsets)})
        rows.append(row)
    columns = ["product_code", "target_date", "point", "error_days", "reason"]
    result = pd.DataFrame(rows, columns=columns + [level_column(l) for l in config.quantile_levels])
    # Keep key dtypes when no product has history yet, so callers can still merge.
    return result.astype({"product_code": past["product_code"].dtype, "target_date": "datetime64[ns]"})


def rolling_backtest(
    daily: pd.DataFrame,
    hourly: pd.DataFrame,
    eval_dates,
    config: BaselineConfig,
    selling_hours: tuple[int, int] | None = None,
    point: PointForecast | None = None,
) -> pd.DataFrame:
    """One row per product-day of ``daily`` on ``eval_dates``, with forecast and outcome.

    Adds ``actual`` (observed sales of the target day) and ``status`` of that day.
    A product with no data before the target day gets reason ``no_history``. The pair
    set (and so the coverage denominator) is the product-days that have a row in
    ``daily``; a product with no row on a target day is not a pair.
    """
    daily = daily.reset_index(drop=True)
    if daily.duplicated(["product_code", "date"]).any():
        raise ValueError("daily must have one row per product_code and date")
    forecasts = pd.concat(
        [forecast_for_day(daily, hourly, day, config, selling_hours, point) for day in sorted(set(eval_dates))],
        ignore_index=True,
    )
    outcome = daily[daily["date"].isin(pd.DatetimeIndex(eval_dates))].copy()
    outcome["status"] = stock_status(daily, hourly, selling_hours)[outcome.index].to_numpy()
    outcome = outcome.rename(columns={"date": "target_date", "sale_qty": "actual"})
    keys = ["product_code", "target_date"]
    result = outcome[keys + ["actual", "status"]].merge(forecasts, on=keys, how="left", indicator=True)
    unforecast = result["_merge"] == "left_only"
    result.loc[unforecast, "reason"] = NO_HISTORY
    result.loc[unforecast, "error_days"] = 0
    result["error_days"] = result["error_days"].astype("int64")
    return result.drop(columns="_merge").sort_values(keys, ignore_index=True)


def summarize(results: pd.DataFrame, config: BaselineConfig, scenarios: list[dict[str, object]]) -> dict:
    """MAE/WAPE/bias of the 0.50 level and the point, coverage, simulated in-stock cost.

    Errors and costs use only in-stock target days with a full quantile result. Cost
    on stockout days needs recovered demand (module A), so those days are counted only.
    """
    median = level_column(0.5)
    if median not in results:
        raise ValueError("quantile_levels must include 0.5 to report the median metrics")
    columns = [level_column(l) for l in config.quantile_levels]
    has_result = results["reason"].isna() & results[columns].notna().all(axis=1)
    scored = results[has_result & (results["status"] == IN_STOCK)]
    summary: dict[str, object] = {
        "pairs_total": len(results),
        "pairs_with_result": int(has_result.sum()),
        "coverage": float(has_result.mean()) if len(results) else float("nan"),
        "pairs_scored_in_stock": len(scored),
        "pairs_with_result_by_status": results[has_result]["status"].value_counts().sort_index().to_dict(),
        "missing_reasons": results["reason"].value_counts().sort_index().to_dict(),
        "median": _metrics(scored["actual"], scored[median]),
        "point": _metrics(scored["actual"], scored["point"]),
        "cost": {},
    }
    for scenario in scenarios:
        ordered = [
            recommend(list(zip(config.quantile_levels, row)), scenario["cost_over"], scenario["cost_under"]).recommended_qty
            for row in scored[columns].itertuples(index=False)
        ]
        cost = simulated_cost(scored["actual"], ordered, np.ones(len(scored), bool), scenario["cost_over"], scenario["cost_under"])
        summary["cost"][scenario["name"]] = {"in_stock_cost": cost["in_stock_cost"], "in_stock_days": cost["in_stock_days"]}
    return summary


def _metrics(actual: pd.Series, forecast: pd.Series) -> dict[str, float]:
    return {"mae": mae(actual, forecast), "wape": wape(actual, forecast), "bias": bias(actual, forecast)}
