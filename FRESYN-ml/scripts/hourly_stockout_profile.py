"""Profile hourly stock-out flags and hourly sales on two reproducible samples.

Usage: python scripts/hourly_stockout_profile.py
Sample 1 is the 50-series store sample of explore_freshretailnet.py. Sample 2 takes
10 stores ranked by sha256(fresyn-v1-stores:<store_id>) and 5 products per store
ranked by sha256(fresyn-v1:<store_id>:<product_id>). Output: data/processed/hourly_profile.json.
"""

from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from explore_freshretailnet import FILES, REVISION, ROOT, ensure_source, sample_keys

STORES = 10
PRODUCTS_PER_STORE = 5
OPEN, CLOSE = 6, 22  # hours [6, 22) as in stock_hour6_22_cnt


def rank(text: str) -> bytes:
    return hashlib.sha256(text.encode()).digest()


def multi_store_keys(train_path) -> pd.DataFrame:
    keys = pq.read_table(train_path, columns=["store_id", "product_id"]).to_pandas().drop_duplicates()
    stores = sorted(keys.store_id.unique(), key=lambda store: rank(f"fresyn-v1-stores:{store}"))[:STORES]
    chosen = []
    for store in stores:
        products = sorted(keys.loc[keys.store_id == store, "product_id"],
                          key=lambda product: rank(f"fresyn-v1:{store}:{product}"))
        chosen += [(int(store), int(product)) for product in products[:PRODUCTS_PER_STORE]]
    return pd.DataFrame(chosen, columns=["store_id", "product_id"])


def load(path, keys: pd.DataFrame) -> pd.DataFrame:
    stores = [int(store) for store in keys.store_id.unique()]
    frame = pq.read_table(path, filters=[("store_id", "in", stores)]).to_pandas()
    frame = frame.merge(keys, on=["store_id", "product_id"])
    return frame.sort_values(["store_id", "product_id", "dt"]).reset_index(drop=True)


def profile(frame: pd.DataFrame) -> dict:
    flags = np.asarray(frame.hours_stock_status.tolist(), dtype=np.int8)
    sales = np.asarray(frame.hours_sale.tolist(), dtype=np.float64)
    inside = np.zeros(24, dtype=bool)
    inside[OPEN:CLOSE] = True

    def window(mask: np.ndarray) -> dict:
        total = float(sales[:, mask].sum())
        flagged = float((sales[:, mask] * (flags[:, mask] == 1)).sum())
        return {"flag_one_share": round(float((flags[:, mask] == 1).mean()), 4),
                "sales_total": round(total, 2), "sales_in_flagged_hours": round(flagged, 2),
                "sales_in_flagged_share": round(flagged / total, 4) if total else None}

    per_hour = [{"hour": hour, "rows_known": int(len(flags)),
                 "flag_one_share": round(float((flags[:, hour] == 1).mean()), 4),
                 "sales_total": round(float(sales[:, hour].sum()), 2),
                 "sales_in_flagged_hours": round(float(sales[flags[:, hour] == 1, hour].sum()), 2)}
                for hour in range(24)]
    matches = flags[:, OPEN:CLOSE].sum(axis=1) == frame.stock_hour6_22_cnt.to_numpy()
    per_store = []
    for store, index in frame.groupby("store_id").indices.items():
        per_store.append({
            "store_id": int(store), "rows": int(len(index)),
            "series": int(frame.iloc[index].product_id.nunique()),
            "match_6_to_21": round(float(matches[index].mean()), 4),
            "flag_one_share_inside": round(float((flags[index][:, inside] == 1).mean()), 4),
            "flag_one_share_outside": round(float((flags[index][:, ~inside] == 1).mean()), 4),
            "sales_share_outside": round(float(sales[index][:, ~inside].sum() / max(sales[index].sum(), 1e-12)), 4),
        })
    return {
        "rows": int(len(frame)), "series": int(frame[["store_id", "product_id"]].drop_duplicates().shape[0]),
        "stores": int(frame.store_id.nunique()),
        "flag_values": sorted(np.unique(flags).tolist()),
        "match_6_to_21": f"{int(matches.sum())}/{len(matches)}",
        "inside_6_to_21": window(inside), "outside_6_to_21": window(~inside),
        "per_hour": per_hour, "per_store": per_store,
    }


def main() -> None:
    train_path, eval_path = (ensure_source(split) for split in FILES)
    samples = {"store_50_series": sample_keys(train_path, 50), "ten_stores": multi_store_keys(train_path)}
    report = {"source": "Dingdong-Inc/FreshRetailNet-50K (CC BY 4.0)", "revision": REVISION,
              "window": f"[{OPEN},{CLOSE})", "samples": {}}
    for name, keys in samples.items():
        report["samples"][name] = {"selection_keys": len(keys)}
        for split, path in (("train", train_path), ("eval", eval_path)):
            report["samples"][name][split] = profile(load(path, keys))
    output = ROOT / "data" / "processed" / "hourly_profile.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
