"""Audit a pinned FreshRetailNet-50K snapshot and select reproducible series.

Usage: python scripts/explore_freshretailnet.py --series 50
Source files stay under data/raw (ignored by Git). Outputs stay under data/processed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from fresyn_ml.data import freshretailnet_to_csv, validate_csv

REVISION = "08c1fab7f9257bc73679d415d65d644165d351d4"
FILES = {
    "train": "6706832db892bbae4969c19d87e07975d2543d2ba7d7d4756360654785de5a3d",
    "eval": "1b118840664280c6b88bffc84c80ee1f54c05d911e354b7599e5da10995e960e",
}
BASE = f"https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K/resolve/{REVISION}/data"
ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def ensure_source(split: str) -> Path:
    path = ROOT / "data" / "raw" / f"{split}.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    expected = FILES[split]
    if path.exists() and sha256(path) == expected:
        return path
    temp = path.with_suffix(".part")
    with urlopen(f"{BASE}/{split}.parquet", timeout=60) as response, temp.open("wb") as out:
        for block in iter(lambda: response.read(1024 * 1024), b""):
            out.write(block)
    actual = sha256(temp)
    if actual != expected:
        temp.unlink(missing_ok=True)
        raise ValueError(f"{split}: SHA-256 mismatch: {actual}")
    temp.replace(path)
    return path


def sample_keys(train_path: Path, count: int) -> pd.DataFrame:
    keys = pq.read_table(train_path, columns=["store_id", "product_id"]).to_pandas()
    stores = keys.drop_duplicates().groupby("store_id").size().sort_values(ascending=False)
    eligible = stores[stores >= count]
    if eligible.empty:
        raise ValueError(f"No store with {count} distinct product series")
    store_id = int(eligible.index[0])
    product_ids = sorted(keys.loc[keys.store_id == store_id, "product_id"].unique())
    ranked = sorted(product_ids, key=lambda item: hashlib.sha256(f"fresyn-v1:{store_id}:{item}".encode()).digest())
    return pd.DataFrame({"store_id": store_id, "product_id": ranked[:count]})


def select_rows(path: Path, keys: pd.DataFrame) -> pd.DataFrame:
    # Scan only row groups intersecting the chosen store when statistics exist.
    table = pq.read_table(path, filters=[("store_id", "==", int(keys.store_id.iloc[0]))])
    frame = table.to_pandas()
    return frame[frame.product_id.isin(keys.product_id)].sort_values(["store_id", "product_id", "dt"]).reset_index(drop=True)


def audit(frame: pd.DataFrame) -> dict:
    vectors = frame["hours_stock_status"].tolist()
    sales = frame["hours_sale"].tolist()
    lengths_status = pd.Series([len(v) if v is not None else -1 for v in vectors]).value_counts().to_dict()
    lengths_sales = pd.Series([len(v) if v is not None else -1 for v in sales]).value_counts().to_dict()
    valid = [i for i, (a, b) in enumerate(zip(vectors, sales)) if a is not None and b is not None and len(a) == len(b) == 24]
    status = np.asarray([vectors[i] for i in valid], dtype=np.int8)
    hourly_sales = np.asarray([sales[i] for i in valid], dtype=np.float64)
    counts = frame.iloc[valid].stock_hour6_22_cnt.to_numpy()
    daily = frame.iloc[valid].sale_amount.to_numpy()
    dates = pd.to_datetime(frame.dt, errors="coerce")
    duplicate_keys = int(frame.duplicated(["store_id", "product_id", "dt"]).sum())
    continuity = frame.assign(parsed_date=dates).groupby(["store_id", "product_id"]).parsed_date.agg(["min", "max", "nunique"])
    expected_days = (continuity["max"] - continuity["min"]).dt.days + 1
    return {
        "rows": len(frame), "series": int(len(continuity)), "date_min": str(dates.min().date()), "date_max": str(dates.max().date()),
        "missing_by_column": {k: int(v) for k, v in frame.isna().sum().items()},
        "duplicate_store_product_date": duplicate_keys,
        "invalid_dates": int(dates.isna().sum()),
        "series_with_date_gaps": int((expected_days != continuity["nunique"]).sum()),
        "status_vector_lengths": {str(k): int(v) for k, v in lengths_status.items()},
        "sales_vector_lengths": {str(k): int(v) for k, v in lengths_sales.items()},
        "valid_24h_rows": len(valid),
        "status_values": sorted(np.unique(status).tolist()),
        "status_one_equals_stockout_6_to_21": int(np.sum(status[:, 6:22].sum(axis=1) == counts)),
        "status_zero_equals_stockout_6_to_21": int(np.sum((status[:, 6:22] == 0).sum(axis=1) == counts)),
        "status_one_equals_stockout_6_to_22": int(np.sum(status[:, 6:23].sum(axis=1) == counts)),
        "sale_hourly_minus_daily_max_abs": float(np.max(np.abs(hourly_sales.sum(axis=1) - daily))),
        "negative_daily_sales": int(np.sum(daily < 0)),
        "negative_hourly_sales": int(np.sum(hourly_sales < 0)),
        "stockout_hours_outside_0_16": int(np.sum((counts < 0) | (counts > 16))),
        "daily_sale_quantiles": {str(q): float(np.quantile(daily, q)) for q in (0, .25, .5, .75, .95, 1)},
        "discount_outside_0_1": int(((frame.discount < 0) | (frame.discount > 1)).sum()),
    }


def export_fixture(frame: pd.DataFrame) -> None:
    """Write two complete training series as a small, attributed CSV fixture."""
    chosen = frame.product_id.drop_duplicates().iloc[:2]
    subset = frame[frame.product_id.isin(chosen)].copy()
    fixture = freshretailnet_to_csv(subset)
    result = validate_csv(fixture.astype(str))
    if result["total_errors"]:
        raise ValueError(f"Generated fixture failed CSV contract: {result['details'][:3]}")
    path = ROOT / "tests" / "fixtures" / "freshretailnet_train_sample.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    fixture.to_csv(path, index=False)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--series", type=int, default=50)
    args = parser.parse_args()
    if not 2 <= args.series <= 200:
        parser.error("--series must be between 2 and 200")
    train_path, eval_path = (ensure_source(split) for split in FILES)
    keys = sample_keys(train_path, args.series)
    output = ROOT / "data" / "processed"
    output.mkdir(parents=True, exist_ok=True)
    report = {"source": "Dingdong-Inc/FreshRetailNet-50K", "revision": REVISION,
              "source_sha256": FILES, "selection": "largest store by distinct products, then sha256(fresyn-v1:store_id:product_id)",
              "store_id": int(keys.store_id.iloc[0]), "product_ids": [int(v) for v in keys.product_id]}
    for split, path in (("train", train_path), ("eval", eval_path)):
        frame = select_rows(path, keys)
        destination = output / f"sample_{split}.parquet"
        frame.to_parquet(destination, index=False)
        if split == "train":
            export_fixture(frame)
        report[split] = audit(frame)
        report[split]["sample_sha256"] = sha256(destination)
    report["fixture_sha256"] = sha256(ROOT / "tests" / "fixtures" / "freshretailnet_train_sample.csv")
    (output / "audit.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
