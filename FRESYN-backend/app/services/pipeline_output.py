"""Validate the ML boundary, including the values PostgreSQL will actually store."""

import json
from dataclasses import asdict
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext

import pandas as pd
import numpy as np

from fresyn_ml.pipeline import PipelineOutputError, WARNINGS, validate_output


def invalid():
    raise PipelineOutputError(["Output does not satisfy the storage contract"])


def quantity(value):
    try:
        with localcontext() as context:
            context.prec = 40
            number = Decimal(str(value))
            if not number.is_finite() or number < 0:
                invalid()
            rounded = number.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
            if rounded >= Decimal("100000000000000"):
                invalid()
            return rounded
    except (InvalidOperation, ValueError):
        invalid()


def storage_rows(result, daily, config, product_ids, *, dataset_id, run_id):
    """Never fill missing output, coerce unknown flags, or publish partial products."""
    validate_output(result, daily, config)
    metadata = result.metadata
    if (not isinstance(metadata, dict) or metadata.get("metadata_version") != "1"
            or metadata.get("quantile_levels") != list(config.quantile_levels)
            or not isinstance(metadata.get("config"), dict)
            or not isinstance(metadata.get("libraries"), dict) or "seed" not in metadata):
        invalid()
    json.dumps(metadata, allow_nan=False)
    if json.dumps(metadata["config"], sort_keys=True) != json.dumps(asdict(config), sort_keys=True):
        invalid()
    if not {"python", "numpy", "pandas", "fresyn_ml", "lightgbm"} <= metadata["libraries"].keys():
        invalid()
    base = {"dataset_id": dataset_id, "run_id": run_id}
    products = [{**base, "product_id": product_ids[row.product_code],
                 "result_status": row.result_status, "warnings": row.warnings}
                for row in result.products.itertuples(index=False)]
    expected = {(row.product_code, row.date.date()): getattr(row, "stored_qty", row.sale_qty)
                for row in daily.itertuples(index=False)}
    recovered, seen = [], set()
    for row in result.recovered.itertuples(index=False):
        key = (row.product_code, pd.Timestamp(row.date).date())
        if key not in expected or key in seen or float(row.observed_qty) != float(expected[key]):
            invalid()
        seen.add(key)
        if (not isinstance(row.warnings, list) or len(set(row.warnings)) != len(row.warnings)
                or not set(row.warnings) <= WARNINGS or not isinstance(row.method, str) or not row.method):
            invalid()
        flag = None if pd.isna(row.is_censored) else row.is_censored
        if flag is not None and not isinstance(flag, (bool, np.bool_)):
            invalid()
        value = None
        if not pd.isna(row.recovered_qty):
            # ML copies/floors observed demand in float; retain its exact DB value.
            source = expected[key] if float(row.recovered_qty) == float(expected[key]) else row.recovered_qty
            value = quantity(source)
        if value is not None and value < quantity(expected[key]):
            invalid()
        recovered.append({**base, "product_id": product_ids[row.product_code], "sales_date": key[1],
                          "recovered_qty": value, "is_censored": None if flag is None else bool(flag),
                          "method": row.method})
    if seen != set(expected):
        invalid()
    quantiles, groups, keys = [], {}, set()
    for row in result.quantiles.itertuples(index=False):
        if row.product_code not in product_ids or not isinstance(row.method, str) or not row.method:
            invalid()
        origin, target = pd.Timestamp(row.forecast_origin_date).date(), pd.Timestamp(row.target_date).date()
        level = Decimal(str(row.quantile_level))
        if not level.is_finite() or not 0 < level < 1 or level != level.quantize(Decimal("0.000001")):
            invalid()
        if row.kind == "backtest" and (row.product_code, target) not in expected:
            invalid()
        key = (row.product_code, target, row.kind, row.method)
        if (*key, level) in keys:
            invalid()
        keys.add((*key, level))
        value = quantity(row.value)
        groups.setdefault(key, []).append((level, value))
        quantiles.append({**base, "product_id": product_ids[row.product_code], "kind": row.kind,
                          "method": row.method, "forecast_origin_date": origin, "target_date": target,
                          "quantile_level": level, "value": value})
    grid = [Decimal(str(level)) for level in config.quantile_levels]
    if not grid or len(set(grid)) != len(grid) or grid != sorted(grid):
        invalid()
    for group in groups.values():
        ordered = sorted(group)
        if [level for level, _ in ordered] != grid or any(a[1] > b[1] for a, b in zip(ordered, ordered[1:])):
            invalid()
    return products, recovered, quantiles
