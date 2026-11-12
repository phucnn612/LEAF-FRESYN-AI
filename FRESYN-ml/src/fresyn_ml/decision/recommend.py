"""Module C: the order level that minimises one-period (newsvendor) expected cost.

See docs/03-Ky-thuat/Mo-dun-C-Quyet-dinh-nhap-hang.md. Pure arithmetic: no model,
no I/O. ``cost_over`` is ``c_d`` (cost of one surplus unit) and ``cost_under`` is
``c_t`` (cost of one missing unit).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date
from numbers import Real
from typing import Sequence

import numpy as np

ALPHA_CLAMPED = "alpha_clamped"


class CostInvalid(ValueError):
    """A cost is zero, negative, infinite or not a number (code ``cost_invalid``)."""

    code = "cost_invalid"


class QuantilesInvalid(ValueError):
    """Module B returned a quantile series that cannot be interpolated (internal error)."""

    code = "quantiles_invalid"


@dataclass(frozen=True)
class Recommendation:
    alpha: float
    recommended_qty: float
    target_date: date | None
    warnings: tuple[str, ...]


def check_costs(cost_over: object, cost_under: object) -> None:
    """Raise ``CostInvalid`` unless both costs are finite real numbers > 0."""
    for name, cost in (("cost_over", cost_over), ("cost_under", cost_under)):
        if isinstance(cost, bool) or not isinstance(cost, Real) or not math.isfinite(cost) or cost <= 0:
            raise CostInvalid(f"{name} must be a finite number > 0, got {cost!r}")


def alpha_for(cost_over: float, cost_under: float) -> float:
    """Return ``c_t / (c_t + c_d)``, the quantile level to order at."""
    check_costs(cost_over, cost_under)
    scale = max(cost_over, cost_under)
    over, under = cost_over / scale, cost_under / scale
    return float(under / (under + over))


def interpolate(quantiles: Sequence[tuple[float, float]], alpha: float) -> tuple[float, bool]:
    """Linear interpolation of ``quantiles`` at ``alpha``; returns ``(value, clamped)``.

    Outside the grid the nearest level's value is returned with ``clamped=True``;
    there is no extrapolation.
    """
    if len(quantiles) == 0:
        raise QuantilesInvalid("quantile series is empty")
    levels = np.array([level for level, _ in quantiles], dtype=float)
    values = np.array([value for _, value in quantiles], dtype=float)
    if not (np.isfinite(levels).all() and np.isfinite(values).all()):
        raise QuantilesInvalid("quantile levels and values must be finite")
    if (levels <= 0).any() or (levels >= 1).any() or (np.diff(levels) <= 0).any():
        raise QuantilesInvalid("levels must be strictly increasing inside (0, 1)")
    if (values < 0).any() or (np.diff(values) < 0).any():
        raise QuantilesInvalid("values must be >= 0 and non-decreasing")
    clamped = bool(alpha < levels[0] or alpha > levels[-1])
    return float(np.interp(alpha, levels, values)), clamped


def recommend(
    quantiles: Sequence[tuple[float, float]],
    cost_over: float,
    cost_under: float,
    target_date: date | None = None,
) -> Recommendation:
    """Order level for the target day from demand quantiles and the two costs."""
    alpha = alpha_for(cost_over, cost_under)
    quantity, clamped = interpolate(quantiles, alpha)
    return Recommendation(
        alpha=alpha,
        recommended_qty=quantity,
        target_date=target_date,
        warnings=(ALPHA_CLAMPED,) if clamped else (),
    )
