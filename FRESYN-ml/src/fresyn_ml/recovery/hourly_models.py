"""Experimental hourly recovery models evaluated with forward-only weekly fits."""

from __future__ import annotations

from typing import Literal

import numpy as np
import pandas as pd
import lightgbm as lgb

from fresyn_ml.data.working import load_selling_hours
from fresyn_ml.evaluation.metrics import IN_STOCK, STOCKOUT, stock_status

from .hourly_profile import (
    NOT_RECOVERED,
    OBSERVED,
    RESULT_COLUMNS,
    W_NO_HOURLY_SALES,
    W_NO_SIGNAL,
    W_UNRECOVERABLE,
    _wide,
)

Model = Literal["hourly_lightgbm", "dlinear_adapted"]


def _hour_features(sales, visible, products, weekdays, rows, hours):
    slots = np.arange(sales.shape[1])
    left = np.where(visible[rows] & (slots < hours[:, None]), slots, -1).max(axis=1)
    right = np.where(visible[rows] & (slots > hours[:, None]), slots, len(slots)).min(axis=1)
    values = np.where(visible, sales, 0.0)
    count = visible.sum(axis=1)
    mean = values.sum(axis=1) / np.maximum(count, 1)
    return np.column_stack([
        products[rows], weekdays[rows], hours, count[rows], mean[rows],
        np.where(left >= 0, values[rows, left], np.nan),
        np.where(right < len(slots), values[rows, np.minimum(right, len(slots) - 1)], np.nan),
        hours - left, right - hours,
    ])


def _dlinear_features(sales, visible):
    # Decompose zero-filled inputs into a five-hour moving average and residual.
    values = np.where(visible, sales, 0.0)
    padded = np.pad(values, ((0, 0), (2, 2)), mode="edge")
    trend = np.lib.stride_tricks.sliding_window_view(padded, 5, axis=1).mean(axis=-1)
    return np.column_stack([trend, values - trend, visible, np.ones(len(sales))])


def _estimate(method, train, available, train_products, train_weekdays,
              target, visible, target_products, target_weekdays):
    # Artificially hide a suffix in historical inputs. Labels come only from
    # known in-stock hours within that suffix, including hours with zero sales.
    rng = np.random.default_rng(0)
    cut = rng.integers(train.shape[1], size=len(train))
    before_cut = np.arange(train.shape[1]) < cut[:, None]
    train_visible = available & before_cut
    labels = available & ~before_cut
    predictions = np.full(target.shape, np.nan)
    if not labels.any():
        return predictions

    if method == "hourly_lightgbm":
        rows, hours = np.where(labels)
        features = _hour_features(train, train_visible, train_products, train_weekdays, rows, hours)
        dataset = lgb.Dataset(features, label=train[rows, hours], categorical_feature=[0, 1, 2])
        model = lgb.train(
            {
                "objective": "regression", "learning_rate": 0.05, "num_leaves": 15,
                "min_data_in_leaf": 30, "num_threads": 1, "seed": 0, "verbosity": -1,
                "deterministic": True, "force_col_wise": True,
            },
            dataset,
            num_boost_round=200,
        )
        rows, hours = np.where(~visible & labels.any(axis=0))
        if len(rows):
            features = _hour_features(target, visible, target_products, target_weekdays, rows, hours)
            predictions[rows, hours] = model.predict(features, num_threads=1)
        return predictions

    # DLinear-style masked imputation with direct ridge fits for each output
    # hour. The moving-average and residual branches enter linearly.
    features = _dlinear_features(train, train_visible)
    predict = _dlinear_features(target, visible)
    penalty = np.eye(features.shape[1])
    penalty[-1, -1] = 0.0  # leave the intercept unpenalized
    for hour in np.flatnonzero(labels.any(axis=0)):
        mask = labels[:, hour]
        x = features[mask]
        weights = np.linalg.solve(x.T @ x + penalty, x.T @ train[mask, hour])
        predictions[:, hour] = predict @ weights
    return predictions


def recover_hourly_model(
    daily: pd.DataFrame,
    hourly: pd.DataFrame,
    method: Model,
    selling_hours: tuple[int, int] | None = None,
) -> pd.DataFrame:
    """Return the module A schema with models fit on dates before each target week.

    Week boundaries are Mondays. Inference uses visible hours of the target day.
    A missing estimate stays missing if an imputed hour has no training labels.
    """
    if method not in ("hourly_lightgbm", "dlinear_adapted"):
        raise ValueError(f"unknown hourly recovery method: {method}")
    start, end = selling_hours or load_selling_hours()
    window = list(range(start, end + 1))
    daily = daily.sort_values(["product_code", "date"], ignore_index=True)
    keys = pd.MultiIndex.from_frame(daily[["product_code", "date"]])
    sales = _wide(hourly, "sale_qty", keys).astype(float).to_numpy()
    clear = _wide(hourly, "is_stockout", keys).eq(False).fillna(False).to_numpy(dtype=bool)[:, window]
    status = stock_status(daily, hourly, (start, end))
    observed = daily["sale_qty"].to_numpy(dtype=float)
    estimates = np.where(status.eq(IN_STOCK), observed, np.nan)
    has_sales = np.isfinite(sales).all(axis=1)
    targets = status.eq(STOCKOUT).to_numpy() & has_sales
    dates = daily["date"]
    weekday = dates.dt.day_of_week.to_numpy()
    weeks = dates.dt.to_period("W-SUN").dt.start_time
    in_window = sales[:, window]
    outside = np.delete(sales, window, axis=1).sum(axis=1)

    for week in weeks[targets].unique():
        before = (dates < week).to_numpy()
        train = before & (clear & np.isfinite(in_window)).any(axis=1)
        if not train.any():
            continue
        target = targets & weeks.eq(week).to_numpy()
        # Build category IDs from training only so future products cannot alter a fit.
        products = pd.Index(daily.loc[train, "product_code"].unique())
        train_ids = products.get_indexer(daily.loc[train, "product_code"])
        target_ids = products.get_indexer(daily.loc[target, "product_code"])
        filled = _estimate(
            method, in_window[train], clear[train] & np.isfinite(in_window[train]),
            train_ids, weekday[train], in_window[target], clear[target], target_ids, weekday[target],
        )
        quantities = np.where(clear[target], in_window[target], np.maximum(0.0, filled))
        estimates[target] = np.maximum(observed[target], outside[target] + quantities.sum(axis=1))

    censored = status.map({IN_STOCK: False, STOCKOUT: True}).astype("boolean")
    warnings = [
        [W_NO_SIGNAL] if pd.isna(flag) else
        [W_NO_HOURLY_SALES] if flag and not known else
        [W_UNRECOVERABLE] if np.isnan(estimate) else []
        for flag, known, estimate in zip(censored, has_sales, estimates)
    ]
    return daily.assign(
        observed_qty=observed,
        recovered_qty=pd.array(estimates, dtype="Float64"),
        is_censored=censored,
        method=np.where(status.eq(IN_STOCK), OBSERVED, np.where(np.isnan(estimates), NOT_RECOVERED, method)),
        warnings=warnings,
    )[RESULT_COLUMNS]
