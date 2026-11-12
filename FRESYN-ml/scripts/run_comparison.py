"""Final comparison of module B with the baselines on the last 7 days (ML-10).

Every method forecasts the same 7 evaluation days from data before each day, on the
same quantile grid, and is scored on the product-days all of them cover. Settings
come from ``configs/`` and were fixed by ``scripts/select_config.py`` beforehand.

Methods: ``lightgbm_quantile`` (module B, learns from recovered demand),
``lightgbm_sales`` (same model on observed sales), ``moving_average_7``,
``same_weekday`` and ``fallback_baseline`` (empirical quantiles of recovered demand).

Writes ``reports/tables/comparison.md`` and ``comparison.json`` (tables plus the run
record: data snapshot, code commit, configuration, seed, library versions).

Usage: ``python scripts/run_comparison.py``
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from explore_freshretailnet import REVISION, ensure_source, sample_keys, select_rows
from run_baseline_backtest import PROCESSED, as_upload, load_sample

from fresyn_ml.data import to_working_tables
from fresyn_ml.evaluation import load_cost_scenarios, rolling_backtest, stock_status
from fresyn_ml.evaluation.compare import (
    backtest_to_long,
    calibration,
    common_pairs,
    observed_as_labels,
    per_row,
    relative_change_ci,
    score_methods,
)
from fresyn_ml.forecast import LightGBMQuantile, seasonal_naive
from fresyn_ml.pipeline import load_pipeline_config, run_pipeline

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
DAY = pd.Timedelta(days=1)
MODEL_B, SALES, AVERAGE, WEEKDAY, FALLBACK = "lightgbm_quantile", "lightgbm_sales", "moving_average_7", "same_weekday", "fallback_baseline"
METHODS = [MODEL_B, SALES, AVERAGE, WEEKDAY, FALLBACK]


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def product_groups(daily: pd.DataFrame, hourly: pd.DataFrame, eval_start: pd.Timestamp, hours, source: pd.DataFrame) -> pd.DataFrame:
    """Per product: category group (four largest first-level categories, else other) and
    stock-out level (terciles of the share of stock-out days before the evaluation week)."""
    source = source.drop_duplicates(["store_id", "product_id"])
    source["product_code"] = [f"frn:{s}:{p}" for s, p in zip(source["store_id"], source["product_id"])]
    top = source["first_category_id"].value_counts().index[:4]
    source["category"] = [f"category_{c}" if c in top else "other" for c in source["first_category_id"]]
    before = daily[daily["date"] < eval_start]
    status = stock_status(before, hourly[hourly["date"] < eval_start], hours)
    share = status.eq("stockout").groupby(before["product_code"]).mean().rename("stockout_day_share")
    groups = source[["product_code", "category"]].merge(share, on="product_code")
    groups["stockout_level"] = pd.qcut(groups["stockout_day_share"], 3, labels=["low", "medium", "high"]).astype(str)
    return groups


def markdown(frame: pd.DataFrame, digits: int = 4) -> str:
    def cell(value) -> str:
        if isinstance(value, (float, np.floating)):
            return "" if np.isnan(value) else f"{value:.{digits}f}"
        return str(value)

    lines = ["| " + " | ".join(map(str, frame.columns)) + " |", "|" + "---|" * len(frame.columns)]
    lines += ["| " + " | ".join(cell(v) for v in row) + " |" for row in frame.itertuples(index=False)]
    return "\n".join(lines)


def changes(quantiles, outcomes, method, reference, levels, scenarios, pairs, group="in_stock") -> pd.DataFrame:
    """Relative change of ``method`` against ``reference`` on one group of days, with 95% intervals."""
    a = per_row(quantiles, outcomes, method, levels, scenarios, pairs, group)
    b = per_row(quantiles, outcomes, reference, levels, scenarios, pairs, group)
    rows = []
    for column in [c for c in a.columns if c != "product_code"]:
        point, low, high = relative_change_ci(a[column], b[column], a["product_code"])
        verdict = "lower" if high < 0 else "higher" if low > 0 else "not distinguishable"
        rows.append({"amount": column, "method": method, "reference": reference, "change": point, "ci_low": low, "ci_high": high, "verdict": verdict})
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--series", type=int, help="select this many series from the pinned raw snapshot")
    args = parser.parse_args()
    if args.series is not None and args.series < 1:
        parser.error("--series must be positive")
    if args.series is None:
        source = pd.read_parquet(PROCESSED / "sample_train.parquet")
        frame = load_sample()
        report = TABLES / "comparison.md"
        command = "python scripts/run_comparison.py"
    else:
        train_path = ensure_source("train")
        keys = sample_keys(train_path, args.series)
        source = select_rows(train_path, keys)
        evaluation = select_rows(ensure_source("eval"), keys)
        frame = as_upload(pd.concat([source, evaluation], ignore_index=True))
        report = ROOT.parent / "docs" / "04-Thuc-nghiem" / "Ket-qua" / f"ml-11-{args.series}-chuoi.md"
        command = f"python scripts/run_comparison.py --series {args.series}"
    config = load_pipeline_config()
    levels, scenarios, hours = config.quantile_levels, load_cost_scenarios(), config.selling_hours
    daily, hourly = to_working_tables(frame)
    last = daily["date"].max()
    eval_days = list(pd.date_range(last - (config.backtest_days - 1) * DAY, last))

    result = run_pipeline(daily, hourly, config=config)
    backtest = result.quantiles[result.quantiles["kind"] == "backtest"].drop(columns=["kind", "forecast_origin_date"])
    weekday = rolling_backtest(daily, hourly, eval_days, config.baseline, hours, seasonal_naive)
    sales_model = LightGBMQuantile(hours)
    sales = sales_model.forecast(observed_as_labels(result.recovered), hourly, eval_days[0] - DAY, eval_days, levels)
    sales_long = pd.DataFrame(
        [{"product_code": p, "method": SALES, "target_date": d, "quantile_level": float(l), "value": v}
         for (p, d), values in sales.items() for l, v in zip(levels, values)]
    )
    quantiles = pd.concat([backtest, backtest_to_long(weekday, WEEKDAY, levels), sales_long], ignore_index=True)

    outcomes = daily[daily["date"].isin(eval_days)].rename(columns={"date": "target_date", "sale_qty": "actual"})
    outcomes = outcomes.assign(status=stock_status(daily, hourly, hours)[outcomes.index].to_numpy())
    recovered = result.recovered.rename(columns={"date": "target_date"})[["product_code", "target_date", "recovered_qty"]]
    outcomes = outcomes.merge(recovered, on=["product_code", "target_date"])[["product_code", "target_date", "actual", "status", "recovered_qty"]]

    pairs = common_pairs(quantiles, METHODS, levels)
    overall = score_methods(quantiles, outcomes, METHODS, levels, scenarios, pairs)
    coverage = pd.DataFrame(
        [{"method": m, "pairs_with_result": len(common_pairs(quantiles, [m], levels)), "pairs_total": len(outcomes)} for m in METHODS]
    )
    calibrated = calibration(quantiles, outcomes, METHODS, levels, pairs)
    change = pd.concat(
        [changes(quantiles, outcomes, MODEL_B, reference, levels, scenarios, pairs) for reference in (AVERAGE, SALES, FALLBACK)],
        ignore_index=True,
    )

    change_stockout = pd.concat(
        [changes(quantiles, outcomes, MODEL_B, reference, levels, scenarios, pairs, "stockout") for reference in (AVERAGE, SALES, FALLBACK)],
        ignore_index=True,
    )

    groups = product_groups(daily, hourly, eval_days[0], hours, source)
    breakdown = []
    for column in ("category", "stockout_level"):
        for value, members in groups.groupby(column):
            subset = pairs[pairs.get_level_values(0).isin(members["product_code"])]
            table = score_methods(quantiles, outcomes, [MODEL_B, AVERAGE], levels, scenarios, subset).set_index("method")
            a = per_row(quantiles, outcomes, MODEL_B, levels, scenarios, subset)
            b = per_row(quantiles, outcomes, AVERAGE, levels, scenarios, subset)
            point, low, high = relative_change_ci(a["pinball"], b["pinball"], a["product_code"]) if len(a) else (np.nan,) * 3
            breakdown.append({
                "group": column, "value": value, "products": len(members), "in_stock_pairs": int(table.loc[MODEL_B, "in_stock_pairs"]),
                "wape_model_b": table.loc[MODEL_B, "wape"], "wape_average_7": table.loc[AVERAGE, "wape"],
                "bias_model_b": table.loc[MODEL_B, "bias"], "bias_average_7": table.loc[AVERAGE, "bias"],
                "pinball_change": point, "ci_low": low, "ci_high": high,
                "verdict": "lower" if high < 0 else "higher" if low > 0 else "not distinguishable",
            })
    breakdown = pd.DataFrame(breakdown)

    record = {
        "command": command,
        "data": {"dataset": "Dingdong-Inc/FreshRetailNet-50K", "revision": REVISION, "series": int(daily["product_code"].nunique()), "store_id": int(source["store_id"].iloc[0])},
        "code": {"commit": git("rev-parse", "HEAD"), "uncommitted_changes": bool(git("status", "--porcelain", "--", ".", ":!reports"))},
        "evaluation_days": [eval_days[0].date().isoformat(), eval_days[-1].date().isoformat()],
        "config_files": {name: (ROOT / "configs" / name).read_text(encoding="utf-8") for name in ("model.yaml", "cost.yaml", "data.yaml")},
        "seed": result.metadata["seed"],
        "libraries": result.metadata["libraries"],
        "model_b_fits": result.metadata["model_b"]["fits"],
        "lightgbm_sales_fit": sales_model.stats,
        "python": sys.version.split()[0],
    }
    cost_columns = [c for c in overall.columns if c.startswith("cost_")]
    sections = [
        ("Coverage (product-days with a full quantile result)", coverage),
        (f"Forecast error on {int(overall['in_stock_pairs'].iloc[0])} in-stock product-days common to all methods "
         f"({len(pairs)} common of {len(outcomes)})", overall[["method", "mae", "wape", "bias", "pinball"]]),
        ("Simulated cost on in-stock days (demand = sales)", overall[["method"] + [c for c in cost_columns if "in_stock" in c]]),
        (f"Simulated cost on {int(overall['stockout_recovered_pairs'].iloc[0])} stock-out days (demand = recovered estimate); "
         f"{int(overall['uncounted_pairs'].iloc[0])} days not counted", overall[["method"] + [c for c in cost_columns if "stockout" in c]]),
        ("Calibration: share of in-stock days with sales at or below the quantile", calibrated),
        ("Model B against other methods on in-stock days (relative change, 95% bootstrap interval over products)", change),
        ("Model B against other methods on stock-out days, measured against the recovered estimate "
         "(module B learns from the same estimate, so this is not independent evidence)", change_stockout),
        ("Model B against the 7-day average by group", breakdown),
    ]
    credit = "Source: Dingdong-Inc, FreshRetailNet-50K (CC BY 4.0)."
    text = "\n\n".join(f"### {title}\n\n{markdown(frame)}\n\n{credit}" for title, frame in sections)
    header = (f"# Model comparison, {record['evaluation_days'][0]} to {record['evaluation_days'][1]}\n\n"
              f"Generated by `{command}` at commit `{record['code']['commit'][:7]}`"
              f"{' with uncommitted changes' if record['code']['uncommitted_changes'] else ''}. "
              f"Sales are normalized units; costs are scenario weights, compare within a column.\n\n")
    TABLES.mkdir(parents=True, exist_ok=True)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(header + text + "\n", encoding="utf-8")
    (TABLES / report.with_suffix(".json").name).write_text(json.dumps({
        "record": record,
        **{name: frame.to_dict("records") for name, frame in
           (("coverage", coverage), ("overall", overall), ("calibration", calibrated), ("changes", change),
            ("changes_stockout", change_stockout), ("breakdown", breakdown))},
    }, indent=2, default=str), encoding="utf-8")
    print(header + text)


if __name__ == "__main__":
    main()
