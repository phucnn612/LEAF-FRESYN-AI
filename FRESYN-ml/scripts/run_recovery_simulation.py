"""Measure module A on simulated stock-outs in the 50-series sample.

A share of the days in stock all selling hours is cut at a random hour, module A
recovers them, and the result is compared with the hidden true daily sales. Only
part of the days is simulated so the others still teach the hourly profile.
Run ``scripts/explore_freshretailnet.py`` first.

Usage: ``python scripts/run_recovery_simulation.py [--fraction 0.1] [--seed 0] [--sweep]``
"""

from __future__ import annotations

import argparse
from dataclasses import replace

from run_baseline_backtest import load_sample

from fresyn_ml.data import to_working_tables
from fresyn_ml.evaluation import bias, in_stock_mask, mae, simulate_stockouts, wape
from fresyn_ml.recovery import load_recovery_config, recover_demand

KEYS = ["product_code", "date"]


def measure(daily, hourly, truth, config) -> dict:
    result = recover_demand(daily, hourly, config).merge(truth[KEYS + ["true_qty"]], on=KEYS)
    covered = result[result["recovered_qty"].notna()]
    true, recovered = covered["true_qty"], covered["recovered_qty"].astype(float)
    return {
        "days": len(result),
        "covered": len(covered),
        "methods": result["method"].value_counts().sort_index().to_dict(),
        "recovered": (mae(true, recovered), wape(true, recovered), bias(true, recovered)),
        "observed": (mae(true, covered["observed_qty"]), wape(true, covered["observed_qty"]), bias(true, covered["observed_qty"])),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fraction", type=float, default=0.1, help="share of candidate days to cut")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--sweep", action="store_true", help="also try other threshold values")
    args = parser.parse_args()

    daily, hourly = to_working_tables(load_sample())
    candidates = int(in_stock_mask(daily, hourly).sum())
    sim_daily, sim_hourly, truth = simulate_stockouts(daily, hourly, seed=args.seed, n_days=int(candidates * args.fraction))
    hidden = 1 - truth["observed_qty"].sum() / truth["true_qty"].sum()
    config = load_recovery_config()

    print(f"simulated {len(truth)} of {candidates} in-stock days (seed {args.seed}); {hidden:.1%} of their sales hidden")
    print(f"config: min_available_share={config.min_available_share}, min_profile_days={config.min_profile_days}")
    m = measure(sim_daily, sim_hourly, truth, config)
    print(f"recovered {m['covered']}/{m['days']} days ({m['covered'] / m['days']:.1%}); methods {m['methods']}")
    for name in ("recovered", "observed"):
        mae_, wape_, bias_ = m[name]
        print(f"{name:>9} vs true daily sales: MAE {mae_:.4f}  WAPE {wape_:.4f}  bias {bias_:+.4f}")
    print("note: simulated days are ordinary in-stock days, so this can be optimistic for real stock-outs.")

    if args.sweep:
        print("\nmin_share  min_days  covered  WAPE   bias")
        for share in (0.1, 0.2, 0.3, 0.5):
            for days in (3, 7, 14):
                s = measure(sim_daily, sim_hourly, truth, replace(config, min_available_share=share, min_profile_days=days))
                print(f"{share:>9}  {days:>8}  {s['covered'] / s['days']:>7.1%}  {s['recovered'][1]:.4f} {s['recovered'][2]:+.4f}")


if __name__ == "__main__":
    main()
