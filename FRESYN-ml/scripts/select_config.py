"""Choose model B settings, the error-day threshold and the quantile grid (ML-10).

Uses only days BEFORE the final 7 evaluation days. Three validation weeks at the end
of that period (each trained on the days before it) play the role of the evaluation
week. Rules, fixed before looking at any result:

1. LightGBM settings: the candidate with the lowest mean pinball loss over the
   0.10-0.95 grid on validation days in stock all selling hours, pooled over folds.
2. ``min_error_days`` for the error-quantile baselines. The rule first written here
   (lowest pinball loss on the product-days every candidate covers) was void: on
   shared product-days the threshold does not change the forecast, so every candidate
   scores the same. The threshold only decides which product-days get a result. The
   script therefore reports coverage per candidate and the relative pinball loss
   (loss / mean sales) of product-days grouped by how many error days they had. This is
   a diagnostic, not a selection: the groups differ in products as well as in error
   days, so the value stays a judgement of the ML owner.
3. Grid step 0.05 (18 levels) against step 0.10 plus 0.95 (10 levels): keep 0.05
   unless ordering from the coarse grid costs at most 0.5% more over alpha 0.30-0.90,
   in which case the coarse grid wins because it nearly halves training. The coarse
   grid is trained and sorted on its own levels, as the application would run it. (A
   first version took every other column of the sorted fine-grid output, which is not
   the same thing when quantiles cross; an independent review caught it.)

Writes ``reports/tables/selection.json``. The chosen values are then copied into
``configs/model.yaml`` by hand and kept fixed for the final comparison.

Usage: ``python scripts/select_config.py``
"""

from __future__ import annotations

import json
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
from run_baseline_backtest import load_sample

from fresyn_ml.data import load_selling_hours, to_working_tables
from fresyn_ml.evaluation import BaselineConfig, rolling_backtest, split_by_time, stock_status
from fresyn_ml.evaluation.compare import backtest_to_long, order_levels, pinball_loss, wide
from fresyn_ml.evaluation.cost import daily_cost
from fresyn_ml.forecast import LightGBMQuantile, load_model_config, seasonal_naive
from fresyn_ml.recovery import load_recovery_config, recover_demand

OUT = Path(__file__).resolve().parents[1] / "reports" / "tables" / "selection.json"
DAY = pd.Timedelta(days=1)
FINE = tuple(round(0.10 + 0.05 * i, 2) for i in range(18))  # 0.10 .. 0.95
COARSE = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95)
ALPHAS = tuple(round(0.30 + 0.05 * i, 2) for i in range(13))  # 0.30 .. 0.90
ERROR_DAYS = (7, 14, 21, 28)  # candidate thresholds; bands in the diagnostic
# (num_boost_round, learning_rate, num_leaves, min_data_in_leaf); the first is the ML-09 setting.
CANDIDATES = [
    (200, 0.05, 15, 20),
    (100, 0.05, 15, 20),
    (400, 0.05, 15, 20),
    (200, 0.05, 7, 20),
    (200, 0.05, 31, 20),
    (200, 0.05, 15, 50),
    (200, 0.05, 15, 10),
    (100, 0.10, 15, 20),
    (300, 0.03, 15, 20),
    (100, 0.05, 7, 50),
    (50, 0.05, 7, 50),
    (400, 0.03, 7, 50),
]


def main() -> None:
    hours = load_selling_hours()
    daily, hourly = to_working_tables(load_sample())
    train, _ = split_by_time(daily)
    pre_daily = daily[daily["date"] <= train["date"].max()].reset_index(drop=True)
    pre_hourly = hourly[hourly["date"] <= train["date"].max()]
    last = pre_daily["date"].max()
    folds = [list(pd.date_range(last - (7 * k + 6) * DAY, last - 7 * k * DAY)) for k in range(3)]
    recovered = recover_demand(pre_daily, pre_hourly, load_recovery_config(), hours)
    status = pre_daily[["product_code", "date"]].assign(status=stock_status(pre_daily, pre_hourly, hours))
    truth = pre_daily.merge(status, on=["product_code", "date"]).rename(columns={"date": "target_date", "sale_qty": "actual"})
    truth = truth[truth["status"] == "in_stock"].set_index(["product_code", "target_date"])["actual"]
    print(f"selection period ends {last.date()}; validation weeks start {[f[0].date().isoformat() for f in folds]}")

    def in_stock_rows(table: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        rows = table[table.index.isin(truth.index)]
        return truth.reindex(rows.index).to_numpy(), rows.to_numpy()

    # 1. LightGBM settings.
    base, results, predictions = load_model_config(), [], {}
    for rounds, rate, leaves, leaf in CANDIDATES:
        config = replace(base, num_boost_round=rounds, params={**base.params, "learning_rate": rate, "num_leaves": leaves, "min_data_in_leaf": leaf})
        start, tables, crossings, predicted = time.perf_counter(), [], 0, 0
        for targets in folds:
            model = LightGBMQuantile(hours, config=config)
            out = model.forecast(recovered, pre_hourly, targets[0] - DAY, targets, FINE)
            tables.append(pd.DataFrame.from_dict(out, orient="index", columns=list(FINE)))
            crossings += model.stats["crossing_rows"]
            predicted += model.stats["predicted_rows"]
        table = pd.concat(tables)
        table.index = pd.MultiIndex.from_tuples(table.index, names=["product_code", "target_date"])
        actual, values = in_stock_rows(table)
        key = (rounds, rate, leaves, leaf)
        predictions[key] = table
        results.append({
            "num_boost_round": rounds, "learning_rate": rate, "num_leaves": leaves, "min_data_in_leaf": leaf,
            "pinball": pinball_loss(actual, values, FINE), "in_stock_rows": len(actual),
            "crossing_share": crossings / predicted, "seconds": round(time.perf_counter() - start, 1),
        })
        print(f"  lgbm {key}: pinball {results[-1]['pinball']:.5f}  crossing {results[-1]['crossing_share']:.0%}  {results[-1]['seconds']}s")
    best = min(results, key=lambda r: r["pinball"])
    best_key = (best["num_boost_round"], best["learning_rate"], best["num_leaves"], best["min_data_in_leaf"])
    print(f"chosen LightGBM settings: {best_key}")

    # 2. min_error_days: coverage per candidate and loss by number of error days (diagnostic).
    config = BaselineConfig(window_days=7, min_error_days=min(ERROR_DAYS), quantile_levels=FINE)
    total_pairs = int(pre_daily["date"].isin([d for f in folds for d in f]).sum())
    bands = [(7, 14), (14, 21), (21, 28), (28, 10**6)]
    error_days = []
    for name, point in (("moving_average_7", None), ("same_weekday", seasonal_naive)):
        backtests = pd.concat([rolling_backtest(pre_daily, pre_hourly, targets, config, hours, point) for targets in folds])
        covered = backtests[backtests["reason"].isna()]
        table = wide(backtest_to_long(backtests, name, FINE), name, FINE)
        days = covered.set_index(["product_code", "target_date"])["error_days"]
        for low, high in bands:
            actual, values = in_stock_rows(table[table.index.isin(days[(days >= low) & (days < high)].index)])
            error_days.append({
                "method": name, "error_days_from": low, "error_days_below": None if high > 1000 else high,
                "coverage_if_threshold_is_from": float((days >= low).sum() / total_pairs),
                "in_stock_rows": len(actual), "products": int(days[(days >= low) & (days < high)].index.get_level_values(0).nunique()),
                "relative_pinball": pinball_loss(actual, values, FINE) / actual.mean() if len(actual) else None,
            })
            row = error_days[-1]
            label = f"{low}+" if high > 1000 else f"{low}-{high - 1}"
            shown = "n/a" if row["relative_pinball"] is None else f"{row['relative_pinball']:.3f}"
            print(f"  {name} error days {label}: coverage from {low} = {row['coverage_if_threshold_is_from']:.1%}, "
                  f"{row['in_stock_rows']} in-stock rows of {row['products']} products, relative pinball {shown}")

    # 3. Grid step, with the chosen settings: train each grid on its own levels, then
    #    compare the cost of ordering from it on in-stock validation days.
    chosen = replace(base, num_boost_round=best["num_boost_round"], params={
        **base.params, "learning_rate": best["learning_rate"], "num_leaves": best["num_leaves"], "min_data_in_leaf": best["min_data_in_leaf"]})
    coarse_tables = []
    for targets in folds:
        out = LightGBMQuantile(hours, config=chosen).forecast(recovered, pre_hourly, targets[0] - DAY, targets, COARSE)
        coarse_tables.append(pd.DataFrame.from_dict(out, orient="index", columns=list(COARSE)))
    coarse = pd.concat(coarse_tables)
    coarse.index = pd.MultiIndex.from_tuples(coarse.index, names=["product_code", "target_date"])
    actual, fine_values = in_stock_rows(predictions[best_key])
    coarse_actual, coarse_values = in_stock_rows(coarse.reindex(predictions[best_key].index))
    assert np.array_equal(actual, coarse_actual)
    grid_cost = {"fine_0.05": 0.0, "coarse_0.10_plus_0.95": 0.0}
    for alpha in ALPHAS:
        over, under = 1 - alpha, alpha
        grid_cost["fine_0.05"] += float(daily_cost(actual, order_levels(fine_values, FINE, over, under), over, under).sum())
        grid_cost["coarse_0.10_plus_0.95"] += float(daily_cost(actual, order_levels(coarse_values, COARSE, over, under), over, under).sum())
    extra = grid_cost["coarse_0.10_plus_0.95"] / grid_cost["fine_0.05"] - 1
    chosen_grid = "coarse_0.10_plus_0.95" if extra <= 0.005 else "fine_0.05"
    print(f"grid cost {grid_cost}; coarse costs {extra:+.2%}; chosen grid: {chosen_grid}")

    OUT.write_text(json.dumps({
        "selection_period_end": last.date().isoformat(),
        "validation_weeks": [[f[0].date().isoformat(), f[-1].date().isoformat()] for f in folds],
        "lightgbm_candidates": results, "chosen_lightgbm": best,
        "error_days_diagnostic": error_days,
        "grid_cost": grid_cost, "coarse_extra_cost": extra, "chosen_grid": chosen_grid,
    }, indent=2), encoding="utf-8")
    print(f"written {OUT}")


if __name__ == "__main__":
    main()
