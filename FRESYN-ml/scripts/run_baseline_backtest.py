"""Rolling backtest of the 7-day moving average on the 50-series sample.

Run ``scripts/explore_freshretailnet.py`` first to create ``data/processed/sample_*.parquet``.
Usage: ``python scripts/run_baseline_backtest.py [--json]``
"""

from __future__ import annotations

import argparse
import io
import json
from pathlib import Path

import pandas as pd

from fresyn_ml.data import freshretailnet_to_csv, to_working_tables
from fresyn_ml.evaluation import (
    load_baseline_config,
    load_cost_scenarios,
    rolling_backtest,
    split_by_time,
    summarize,
)

PROCESSED = Path(__file__).resolve().parents[1] / "data" / "processed"


def load_sample() -> pd.DataFrame:
    source = pd.concat([pd.read_parquet(PROCESSED / f"sample_{split}.parquet") for split in ("train", "eval")])
    return as_upload(source)


def as_upload(source: pd.DataFrame) -> pd.DataFrame:
    # Round-trip through CSV text so the input matches what an upload gives the validator.
    text = freshretailnet_to_csv(source).to_csv(index=False)
    return pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", action="store_true", help="print the full summary as JSON")
    args = parser.parse_args()

    config = load_baseline_config()
    daily, hourly = to_working_tables(load_sample())
    _, evaluation = split_by_time(daily)
    results = rolling_backtest(daily, hourly, evaluation["date"].unique(), config)
    summary = summarize(results, config, load_cost_scenarios())

    if args.json:
        print(json.dumps(summary, indent=2, sort_keys=True, default=str))
        return
    print(f"7-day moving average, window={config.window_days}, min_error_days={config.min_error_days}")
    print(f"eval days {evaluation['date'].min().date()} .. {evaluation['date'].max().date()}")
    print(f"pairs with result: {summary['pairs_with_result']}/{summary['pairs_total']} ({summary['coverage']:.1%})")
    print(f"scored (in stock all selling hours): {summary['pairs_scored_in_stock']}")
    print(f"missing reasons: {summary['missing_reasons'] or 'none'}")
    for name in ("median", "point"):
        m = summary[name]
        print(f"{name:>6}: MAE {m['mae']:.4f}  WAPE {m['wape']:.4f}  bias {m['bias']:+.4f}")
    print("simulated cost on in-stock days (scenario weights, normalized units):")
    for name, cost in summary["cost"].items():
        print(f"  {name}: {cost['in_stock_cost']:.4f} over {cost['in_stock_days']} days")


if __name__ == "__main__":
    main()
