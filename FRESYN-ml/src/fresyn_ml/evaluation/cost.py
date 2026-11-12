"""Simulated ordering cost on history (not real money; see Mô-đun C, "Chi phí mô phỏng")."""

from __future__ import annotations

import numpy as np

from fresyn_ml.decision.recommend import check_costs


def daily_cost(demand, ordered, cost_over: float, cost_under: float) -> np.ndarray:
    """Per-day cost ``c_d * max(q - D, 0) + c_t * max(D - q, 0)``."""
    check_costs(cost_over, cost_under)
    d = np.asarray(demand, dtype=float)
    q = np.asarray(ordered, dtype=float)
    if d.shape != q.shape:
        raise ValueError(f"demand and ordered must have the same shape, got {d.shape} and {q.shape}")
    if np.isnan(d).any() or np.isnan(q).any():
        raise ValueError("demand and ordered must not contain NaN")
    return cost_over * np.maximum(q - d, 0.0) + cost_under * np.maximum(d - q, 0.0)


def simulated_cost(demand, ordered, in_stock, cost_over: float, cost_under: float) -> dict[str, float]:
    """Total cost split into days in stock all day and days with a stock-out.

    ``demand`` is observed sales on in-stock days and recovered demand on the others.
    The two groups are reported separately because the second rests on an estimate.
    """
    cost = daily_cost(demand, ordered, cost_over, cost_under)
    mask = np.asarray(in_stock, dtype=bool)
    if mask.shape != cost.shape:
        raise ValueError("in_stock must have the same shape as demand")
    return {
        "in_stock_cost": float(cost[mask].sum()),
        "stockout_cost": float(cost[~mask].sum()),
        "in_stock_days": int(mask.sum()),
        "stockout_days": int((~mask).sum()),
    }
