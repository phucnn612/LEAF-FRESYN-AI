import math
from datetime import date

import pytest

from fresyn_ml.decision import CostInvalid, QuantilesInvalid, alpha_for, recommend
from fresyn_ml.evaluation import daily_cost, simulated_cost

# Example from Mô-đun C, mục 3 (numbers are illustrative, in bags).
GRID = [(0.65, 37.0), (0.70, 38.0), (0.75, 40.0)]


def test_alpha_from_cost_ratio():
    assert alpha_for(1, 3) == 0.75
    assert alpha_for(5, 5) == 0.5
    assert alpha_for(3, 1) == 0.25


@pytest.mark.parametrize("over, under, expected", [
    (1e308, 1e308, .5), (5e307, 1.5e308, .75),
    (1.5e308, 5e307, .25), (5e-324, 5e-324, .5),
    (1e-308, 1e308, 1), (1e308, 1e-308, 0),
])
def test_alpha_remains_finite_at_extreme_cost_scales(over, under, expected):
    result = recommend(GRID, over, under)
    assert math.isfinite(result.alpha) and result.alpha == pytest.approx(expected)
    if 0 < expected < 1:
        assert result.recommended_qty == pytest.approx(recommend(GRID, 1 - expected, expected).recommended_qty)


def test_exact_grid_level_gives_40():
    result = recommend(GRID, cost_over=2000, cost_under=6000, target_date=date(2026, 2, 1))
    assert result.alpha == 0.75
    assert result.recommended_qty == pytest.approx(40.0)
    assert result.target_date == date(2026, 2, 1)
    assert result.warnings == ()


def test_interpolated_level_gives_about_37_3():
    result = recommend(GRID, cost_over=2000, cost_under=4000)
    assert result.alpha == pytest.approx(2 / 3)
    assert result.recommended_qty == pytest.approx(37 + (2 / 3 - 0.65) / 0.05, abs=1e-9)
    assert result.recommended_qty == pytest.approx(37.33, abs=0.01)
    assert result.warnings == ()


def test_scaling_both_costs_keeps_order():
    base = recommend(GRID, 2000, 4000).recommended_qty
    assert recommend(GRID, 1, 2).recommended_qty == pytest.approx(base)
    assert recommend(GRID, 2e6, 4e6).recommended_qty == pytest.approx(base)


def test_higher_shortage_cost_never_lowers_order():
    quantities = [recommend(GRID, 2, c_t).recommended_qty for c_t in (0.1, 0.5, 1, 2, 4, 8, 30, 1000)]
    assert quantities == sorted(quantities)


@pytest.mark.parametrize("bad", [0, -1, math.inf, -math.inf, math.nan, "3", None, True])
def test_invalid_costs_are_rejected(bad):
    with pytest.raises(CostInvalid) as over:
        recommend(GRID, bad, 3)
    assert over.value.code == "cost_invalid"
    with pytest.raises(CostInvalid):
        recommend(GRID, 3, bad)


def test_alpha_outside_grid_is_clamped_with_warning():
    high = recommend(GRID, cost_over=1, cost_under=99)  # alpha 0.99
    assert high.recommended_qty == 40.0
    assert high.warnings == ("alpha_clamped",)
    low = recommend(GRID, cost_over=99, cost_under=1)  # alpha 0.01
    assert low.recommended_qty == 37.0
    assert low.warnings == ("alpha_clamped",)


@pytest.mark.parametrize(
    "bad",
    [[], [(0.7, 5), (0.6, 6)], [(0.5, 5), (0.6, 4)], [(0.5, -1)], [(1.0, 3)], [(0.5, math.nan)]],
)
def test_bad_quantile_series_is_an_internal_error(bad):
    with pytest.raises(QuantilesInvalid):
        recommend(bad, 1, 1)


def test_daily_cost_by_hand():
    # q=10: D=7 -> over 3 * c_d(2) = 6; D=10 -> 0; D=14 -> under 4 * c_t(5) = 20.
    assert daily_cost([7, 10, 14], [10, 10, 10], 2, 5).tolist() == [6.0, 0.0, 20.0]


def test_simulated_cost_splits_groups():
    result = simulated_cost([7, 10, 14, 12], [10, 10, 10, 10], [True, True, False, False], 2, 5)
    assert result == {"in_stock_cost": 6.0, "stockout_cost": 20.0 + 10.0, "in_stock_days": 2, "stockout_days": 2}


def test_simulated_cost_validates_inputs():
    with pytest.raises(CostInvalid):
        simulated_cost([1], [1], [True], 0, 1)
    with pytest.raises(ValueError, match="same shape"):
        simulated_cost([1, 2], [1], [True, True], 1, 1)
