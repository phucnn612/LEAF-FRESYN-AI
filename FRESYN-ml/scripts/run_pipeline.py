"""Run the whole ML flow on a CSV 0.1 file and print the order level per product.

Usage: ``python scripts/run_pipeline.py PATH.csv [--cost-over 1] [--cost-under 1]``
Without PATH it uses the 50-series sample (run ``scripts/explore_freshretailnet.py`` first).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from fresyn_ml.data import to_working_tables, validate_csv
from fresyn_ml.decision import recommend
from fresyn_ml.pipeline import TOMORROW, run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", nargs="?", type=Path, help="CSV 0.1 file; default: 50-series sample")
    parser.add_argument("--cost-over", type=float, default=1.0, help="c_d, cost of one surplus unit")
    parser.add_argument("--cost-under", type=float, default=1.0, help="c_t, cost of one missing unit")
    args = parser.parse_args()

    if args.path:
        frame = pd.read_csv(args.path, dtype=str, keep_default_na=False)
    else:
        from run_baseline_backtest import load_sample

        frame = load_sample()
    report = validate_csv(frame)
    if report["total_errors"]:
        raise SystemExit(f"CSV rejected: {report['total_errors']} error(s), first: {report['details'][:5]}")
    daily, hourly = to_working_tables(frame)
    result = run_pipeline(daily, hourly, progress=lambda step: print(f"[{step}]"))

    target = result.metadata["target_date"]
    tomorrow = result.quantiles[result.quantiles["kind"] == TOMORROW]
    units = daily.groupby("product_code")["quantity_unit"].first()
    print(f"\nOrder level for {target} (c_d={args.cost_over}, c_t={args.cost_under}); not yet minus stock on hand:")
    for row in result.products.itertuples(index=False):
        warnings = ",".join(row.warnings) or "-"
        if row.result_status == "unavailable":
            print(f"  {row.product_code}: no suggestion ({warnings})")
            continue
        group = tomorrow[tomorrow["product_code"] == row.product_code]
        choice = recommend(list(zip(group["quantile_level"], group["value"])), args.cost_over, args.cost_under)
        extra = f" [{','.join(choice.warnings)}]" if choice.warnings else ""
        print(
            f"  {row.product_code}: {choice.recommended_qty:.3f} {units[row.product_code]}"
            f"  alpha={choice.alpha:.2f}  {row.result_status}/{row.method}  warnings={warnings}{extra}"
        )


if __name__ == "__main__":
    main()
