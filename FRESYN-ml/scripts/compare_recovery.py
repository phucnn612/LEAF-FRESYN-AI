"""Compare three recovery methods on the same ML-05 stockout simulation."""

from pathlib import Path
import subprocess
import time

import lightgbm
import numpy as np
import pandas as pd

from explore_freshretailnet import REVISION, sha256
from run_baseline_backtest import PROCESSED, load_sample
from run_recovery_simulation import KEYS

from fresyn_ml.data import to_working_tables
from fresyn_ml.evaluation import bias, in_stock_mask, mae, simulate_stockouts, wape
from fresyn_ml.evaluation.compare import relative_change_ci
from fresyn_ml.recovery import load_recovery_config, recover_demand
from fresyn_ml.recovery.hourly_models import recover_hourly_model

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parent / "docs" / "04-Thuc-nghiem" / "Ket-qua" / "ml-12-phuc-hoi.md"
SEED = 0
FRACTION = 0.1


def main():
    daily, hourly = to_working_tables(load_sample())
    if daily["product_code"].nunique() != 50 or daily["product_code"].str.split(":").str[1].nunique() != 1:
        raise ValueError("prepare the original one-store sample with scripts/explore_freshretailnet.py --series 50")
    candidates = int(in_stock_mask(daily, hourly).sum())
    daily, hourly, cases = simulate_stockouts(daily, hourly, seed=SEED, n_days=int(candidates * FRACTION))
    scored = cases.set_index(KEYS)
    methods = {
        "Hourly profile": lambda: recover_demand(daily, hourly, load_recovery_config()),
        "Hourly LightGBM": lambda: recover_hourly_model(daily, hourly, "hourly_lightgbm"),
        "DLinear (adapted)": lambda: recover_hourly_model(daily, hourly, "dlinear_adapted"),
    }
    elapsed = {}
    for name, recover in methods.items():
        start = time.perf_counter()
        result = recover().set_index(KEYS)["recovered_qty"].astype(float)
        elapsed[name] = time.perf_counter() - start
        scored[name] = result.reindex(scored.index)
    common = scored.dropna(subset=list(methods))
    hidden = 1 - scored["observed_qty"].sum() / scored["true_qty"].sum()
    config = load_recovery_config()
    lines = [
        "# ML-12 recovery comparison",
        "",
        "Run from FRESYN-ml with `python scripts/compare_recovery.py`.",
        "",
        f"ML-05 simulation with seed {SEED}, {len(scored)} cuts from {candidates} eligible in-stock days "
        f"and {hidden:.1%} of total sales hidden. The sample has {daily['product_code'].nunique()} series.",
        f"Hourly profile thresholds are {config.min_available_share} available share and {config.min_profile_days} profile days. "
        f"The other methods fit before each Monday. Only in-stock historical hours supply training labels.",
        "",
        f"## Accuracy on {len(common)} common product-days",
        "",
        "| Method | Coverage across all cuts | MAE | WAPE | Bias | Recovery seconds |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    truth = common["true_qty"]
    for name in ("observed_qty", *methods):
        pred = common[name]
        elapsed_text = f"{elapsed[name]:.2f}" if name in elapsed else "—"
        label = "Observed sales" if name == "observed_qty" else name
        lines.append(
            f"| {label} | {scored[name].count()}/{len(scored)} | {mae(truth, pred):.4f} | "
            f"{wape(truth, pred):.4f} | {bias(truth, pred):+.4f} | {elapsed_text} |"
        )
    credit = "Data source: [Dingdong-Inc, FreshRetailNet-50K](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K), CC BY 4.0."
    lines.extend([
        "", credit, "", "## Relative change in absolute error vs hourly profile",
        "",
        "| Method | Change | 95% interval (bootstrap by product) |", "|---|---:|---:|",
    ])
    for name in list(methods)[1:]:
        change, low, high = relative_change_ci(
            (common[name] - truth).abs(), (common["Hourly profile"] - truth).abs(),
            common.index.get_level_values("product_code"),
        )
        lines.append(f"| {name} | {change:+.1%} | {low:+.1%} to {high:+.1%} |")
    commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    lines.extend([
        "", credit, "", "## Accuracy across all cuts with observed sales as fallback", "",
        "| Method | MAE | WAPE | Bias |", "|---|---:|---:|---:|",
    ])
    truth = scored["true_qty"]
    for name in methods:
        pred = scored[name].fillna(scored["observed_qty"])
        lines.append(f"| {name} | {mae(truth, pred):.4f} | {wape(truth, pred):.4f} | {bias(truth, pred):+.4f} |")
    dirty = bool(subprocess.check_output(
        ["git", "status", "--porcelain", "--", "src", "scripts", "configs"], cwd=ROOT, text=True,
    ).strip())
    lines.extend([
        "", credit, "", "## Scope and provenance", "",
        "- DLinear is a NumPy adaptation of a recovery comparator listed by "
        "[Dingdong-Inc](https://github.com/Dingdong-Inc/frn-50k-baseline/blob/main/README.md#latent-demand-recovery). "
        "It uses one day at a time, a five-hour moving average, availability masks and ridge fits on artificially "
        "hidden hours. The published implementation uses longer windows and PyPOTS neural training. "
        "The [upstream repository license](https://github.com/Dingdong-Inc/frn-50k-baseline/blob/main/LICENSE) "
        "is Apache 2.0. No upstream source is bundled.",
        "- The comparison uses randomly cut in-stock days from one store. Real stockouts may have different demand. "
        "The ML-05 cut also hides sales outside the selling window after each cut, while all three methods only impute within selling hours.",
        f"- Dataset revision `{REVISION}`. Train sample SHA-256 `{sha256(PROCESSED / 'sample_train.parquet')}`, "
        f"eval sample SHA-256 `{sha256(PROCESSED / 'sample_eval.parquet')}`.",
        f"- Run at HEAD `{commit}`. Uncommitted source, script or config changes: {dirty}. "
        f"NumPy {np.__version__}, pandas {pd.__version__}, LightGBM {lightgbm.__version__}.",
    ])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
