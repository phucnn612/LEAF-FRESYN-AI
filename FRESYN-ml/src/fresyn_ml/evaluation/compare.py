"""Compare forecasting methods on the same product-days (Kế hoạch đánh giá).

Input is the long quantile table used by ``run_pipeline``
(``product_code, method, target_date, quantile_level, value``) plus the outcome of
each product-day. Three kinds of evidence are kept apart:

* forecast error and calibration, only on days in stock all selling hours, where
  observed sales are the true demand;
* simulated cost on those days;
* simulated cost on stock-out days against module A's recovered demand, which is an
  estimate, so it is reported separately and never mixed into the first two.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from fresyn_ml.decision import alpha_for

from .backtest import level_column
from .cost import daily_cost
from .metrics import IN_STOCK, STOCKOUT, bias, mae, wape

KEYS = ["product_code", "target_date"]


def backtest_to_long(results: pd.DataFrame, method: str, levels) -> pd.DataFrame:
    """Rows of ``rolling_backtest`` with a full result, as the long quantile table."""
    columns = [level_column(level) for level in levels]
    full = results[results["reason"].isna() & results[columns].notna().all(axis=1)]
    long = full.melt(id_vars=KEYS, value_vars=columns, var_name="column", value_name="value")
    long["quantile_level"] = long["column"].map(dict(zip(columns, map(float, levels))))
    return long.assign(method=method)[["product_code", "method", "target_date", "quantile_level", "value"]]


def observed_as_labels(recovered: pd.DataFrame) -> pd.DataFrame:
    """Module A output with the recovery undone: every day's label is its observed sales.

    Feeds the "LightGBM directly on sales" baseline, which keeps the same features,
    training cut-off and settings as module B.
    """
    return recovered.assign(recovered_qty=recovered["observed_qty"].astype("Float64"))


def wide(quantiles: pd.DataFrame, method: str, levels) -> pd.DataFrame:
    """``levels`` as columns for one method, indexed by product and target day; full rows only."""
    rows = quantiles[quantiles["method"] == method]
    table = rows.pivot(index=KEYS, columns="quantile_level", values="value").reindex(columns=[float(l) for l in levels])
    return table.dropna()


def common_pairs(quantiles: pd.DataFrame, methods, levels) -> pd.MultiIndex:
    """Product-days for which every method has every level."""
    pairs = None
    for method in methods:
        index = wide(quantiles, method, levels).index
        pairs = index if pairs is None else pairs.intersection(index)
    return pairs.sort_values()


def order_levels(values: np.ndarray, levels, cost_over: float, cost_under: float) -> np.ndarray:
    """Module C's order level for each row of quantiles (linear interpolation at alpha, clamped)."""
    alpha = alpha_for(cost_over, cost_under)
    grid = np.asarray(levels, dtype=float)
    return np.array([np.interp(alpha, grid, row) for row in np.asarray(values, dtype=float)])


def pinball_loss(actual, values: np.ndarray, levels) -> float:
    """Mean quantile loss over rows and levels: ``a*max(y-q,0) + (1-a)*max(q-y,0)``."""
    y = np.asarray(actual, dtype=float)[:, None]
    q = np.asarray(values, dtype=float)
    a = np.asarray(levels, dtype=float)[None, :]
    return float((a * np.maximum(y - q, 0) + (1 - a) * np.maximum(q - y, 0)).mean()) if len(y) else float("nan")


def score_methods(quantiles, outcomes, methods, levels, scenarios, pairs: pd.MultiIndex | None = None) -> pd.DataFrame:
    """One row per method on the common pairs.

    ``outcomes`` has ``product_code, target_date, actual, status, recovered_qty``.
    Error columns use in-stock days; ``cost_in_stock_*`` uses them with demand = sales;
    ``cost_stockout_*`` uses stock-out days that module A recovered, with demand =
    recovered demand. Days with unknown status or no recovered demand are only counted.
    """
    pairs = common_pairs(quantiles, methods, levels) if pairs is None else pairs
    outcome = outcomes.set_index(KEYS).reindex(pairs)
    in_stock = (outcome["status"] == IN_STOCK).to_numpy()
    recovered = outcome["recovered_qty"].astype("Float64")
    stockout = ((outcome["status"] == STOCKOUT) & recovered.notna()).to_numpy()
    median = [float(l) for l in levels].index(0.5)
    rows = []
    for method in methods:
        values = wide(quantiles, method, levels).reindex(pairs).to_numpy()
        actual, forecast = outcome["actual"].to_numpy()[in_stock], values[in_stock, median]
        row = {
            "method": method,
            "pairs": len(pairs),
            "in_stock_pairs": int(in_stock.sum()),
            "stockout_recovered_pairs": int(stockout.sum()),
            "uncounted_pairs": int((~in_stock & ~stockout).sum()),
            "mae": mae(actual, forecast),
            "wape": wape(actual, forecast),
            "bias": bias(actual, forecast),
            "pinball": pinball_loss(actual, values[in_stock], levels),
        }
        for scenario in scenarios:
            order = order_levels(values, levels, scenario["cost_over"], scenario["cost_under"])
            demand = np.where(in_stock, outcome["actual"].to_numpy(), recovered.astype(float).fillna(0).to_numpy())
            cost = daily_cost(demand, order, scenario["cost_over"], scenario["cost_under"])
            row[f"cost_in_stock_{scenario['name']}"] = float(cost[in_stock].sum())
            row[f"cost_stockout_{scenario['name']}"] = float(cost[stockout].sum())
        rows.append(row)
    return pd.DataFrame(rows)


def calibration(quantiles, outcomes, methods, levels, pairs: pd.MultiIndex | None = None) -> pd.DataFrame:
    """Share of in-stock days whose sales are at or below each quantile; ideal equals the level."""
    pairs = common_pairs(quantiles, methods, levels) if pairs is None else pairs
    outcome = outcomes.set_index(KEYS).reindex(pairs)
    in_stock = (outcome["status"] == IN_STOCK).to_numpy()
    actual = outcome["actual"].to_numpy()[in_stock][:, None]
    table = {"quantile_level": [float(l) for l in levels]}
    for method in methods:
        values = wide(quantiles, method, levels).reindex(pairs).to_numpy()[in_stock]
        table[method] = (actual <= values).mean(axis=0) if len(actual) else np.full(len(levels), np.nan)
    return pd.DataFrame(table)


def relative_change_ci(a, b, clusters, n_boot: int = 2000, seed: int = 0) -> tuple[float, float, float]:
    """``sum(a)/sum(b) - 1`` with a 95% bootstrap interval, resampling whole clusters (products).

    ``a`` and ``b`` are per-row non-negative amounts of two methods on the same rows
    (absolute errors, costs). Rows of one product move together, so the interval
    reflects how much the answer depends on which products happen to be in the sample.
    Undefined ratios are NaN. If any bootstrap denominator is zero, the interval
    is undefined; those draws are not discarded to manufacture a finite interval.
    """
    frame = pd.DataFrame({"a": np.asarray(a, float), "b": np.asarray(b, float), "c": np.asarray(clusters)})
    sums = frame.groupby("c")[["a", "b"]].sum().to_numpy()
    if not len(sums) or sums[:, 1].sum() == 0:
        return float("nan"), float("nan"), float("nan")
    point = sums[:, 0].sum() / sums[:, 1].sum() - 1
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(sums), size=(n_boot, len(sums)))
    totals = sums[draws].sum(axis=1)
    if (totals[:, 1] == 0).any():
        return float(point), float("nan"), float("nan")
    changes = totals[:, 0] / totals[:, 1] - 1
    low, high = np.quantile(changes, [0.025, 0.975])
    return float(point), float(low), float(high)


def per_row(quantiles, outcomes, method, levels, scenarios, pairs: pd.MultiIndex, group: str = IN_STOCK) -> pd.DataFrame:
    """Per product-day amounts of one method, for ``relative_change_ci``.

    ``group`` is ``in_stock`` (demand = sales) or ``stockout`` (stock-out days module A
    recovered, demand = the recovered estimate).
    """
    outcome = outcomes.set_index(KEYS).reindex(pairs)
    recovered = outcome["recovered_qty"].astype("Float64")
    if group == IN_STOCK:
        mask, demand = (outcome["status"] == IN_STOCK).to_numpy(), outcome["actual"].to_numpy()
    else:
        mask = ((outcome["status"] == STOCKOUT) & recovered.notna()).to_numpy()
        demand = recovered.astype(float).fillna(0).to_numpy()
    values, actual = wide(quantiles, method, levels).reindex(pairs).to_numpy()[mask], demand[mask]
    median = [float(l) for l in levels].index(0.5)
    frame = pd.DataFrame({"product_code": pairs.get_level_values(0)[mask], "abs_error": np.abs(values[:, median] - actual)})
    y, a = actual[:, None], np.asarray(levels, float)[None, :]
    frame["pinball"] = (a * np.maximum(y - values, 0) + (1 - a) * np.maximum(values - y, 0)).mean(axis=1)
    for scenario in scenarios:
        order = order_levels(values, levels, scenario["cost_over"], scenario["cost_under"])
        frame[f"cost_{scenario['name']}"] = daily_cost(actual, order, scenario["cost_over"], scenario["cost_under"])
    return frame
