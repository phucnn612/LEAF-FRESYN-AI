import numpy as np
import pandas as pd
import pytest
from synthetic import make_csv_frame

from fresyn_ml.data import to_working_tables
from fresyn_ml.decision import recommend
from fresyn_ml.evaluation import BaselineConfig, check_cut_future, rolling_backtest
from fresyn_ml.evaluation.compare import (
    backtest_to_long,
    calibration,
    common_pairs,
    observed_as_labels,
    order_levels,
    pinball_loss,
    relative_change_ci,
    score_methods,
    wide,
)
from fresyn_ml.forecast import seasonal_naive

LEVELS = (0.25, 0.5, 0.75)
DAY1, DAY2, DAY3 = pd.Timestamp("2026-01-01"), pd.Timestamp("2026-01-02"), pd.Timestamp("2026-01-03")
EVEN = [{"name": "even", "cost_over": 1, "cost_under": 1}]


def long(method, rows):
    """rows: {(product, day): (q25, q50, q75)}"""
    return pd.DataFrame(
        [
            {"product_code": p, "method": method, "target_date": d, "quantile_level": level, "value": value}
            for (p, d), values in rows.items()
            for level, value in zip(LEVELS, values)
        ]
    )


# Two methods on three product-days. P/DAY1 and P/DAY2 are in stock (sales 10 and 20);
# P/DAY3 is a stock-out with sales 5 and recovered demand 12.
QUANTILES = pd.concat(
    [
        long("low", {("P", DAY1): (6, 8, 10), ("P", DAY2): (14, 16, 18), ("P", DAY3): (8, 10, 12)}),
        long("high", {("P", DAY1): (9, 12, 15), ("P", DAY2): (18, 22, 26), ("P", DAY3): (10, 14, 18)}),
    ],
    ignore_index=True,
)
OUTCOMES = pd.DataFrame(
    {
        "product_code": "P",
        "target_date": [DAY1, DAY2, DAY3],
        "actual": [10.0, 20.0, 5.0],
        "status": ["in_stock", "in_stock", "stockout"],
        "recovered_qty": pd.array([10.0, 20.0, 12.0], dtype="Float64"),
    }
)


def test_pinball_by_hand():
    # y=10 against q25=8 and q75=12: 0.25*2 and 0.25*2.
    assert pinball_loss([10], np.array([[8.0, 12.0]]), (0.25, 0.75)) == pytest.approx(0.5)


def test_order_levels_match_module_c():
    values = np.array([[6.0, 8.0, 10.0], [14.0, 16.0, 18.0]])
    for over, under in ((1, 1), (2, 4), (1, 9), (9, 1)):
        expected = [recommend(list(zip(LEVELS, row)), over, under).recommended_qty for row in values]
        assert order_levels(values, LEVELS, over, under) == pytest.approx(expected)


def test_scores_by_hand():
    table = score_methods(QUANTILES, OUTCOMES, ["low", "high"], LEVELS, EVEN).set_index("method")
    assert table.loc["low", "pairs"] == 3 and table.loc["low", "in_stock_pairs"] == 2
    assert table.loc["low", "stockout_recovered_pairs"] == 1 and table.loc["low", "uncounted_pairs"] == 0
    # Medians 8 and 16 against 10 and 20: errors -2 and -4.
    assert table.loc["low", "mae"] == pytest.approx(3.0)
    assert table.loc["low", "wape"] == pytest.approx(6 / 30)
    assert table.loc["low", "bias"] == pytest.approx(-6 / 30)
    assert table.loc["high", "bias"] == pytest.approx(4 / 30)
    # alpha 0.5 orders the median. In stock: |8-10| + |16-20| = 6. Stock-out vs recovered 12: |10-12| = 2.
    assert table.loc["low", "cost_in_stock_even"] == pytest.approx(6.0)
    assert table.loc["low", "cost_stockout_even"] == pytest.approx(2.0)
    assert table.loc["high", "cost_stockout_even"] == pytest.approx(2.0)


def test_unrecovered_and_unknown_days_are_only_counted():
    outcomes = OUTCOMES.copy()
    outcomes.loc[2, "recovered_qty"] = pd.NA
    table = score_methods(QUANTILES, outcomes, ["low"], LEVELS, EVEN).iloc[0]
    assert table["stockout_recovered_pairs"] == 0 and table["uncounted_pairs"] == 1
    assert table["cost_stockout_even"] == 0.0


def test_calibration_by_hand():
    table = calibration(QUANTILES, OUTCOMES, ["low", "high"], LEVELS).set_index("quantile_level")
    assert table.loc[0.75, "low"] == 0.5  # 10 <= 10 yes, 20 <= 18 no
    assert table.loc[0.25, "high"] == 0.0 and table.loc[0.5, "high"] == 1.0


def test_common_pairs_need_every_level_of_every_method():
    broken = QUANTILES.drop(index=QUANTILES[(QUANTILES["method"] == "high") & (QUANTILES["target_date"] == DAY2)].index[0])
    pairs = common_pairs(broken, ["low", "high"], LEVELS)
    assert list(pairs) == [("P", DAY1), ("P", DAY3)]
    assert len(wide(broken, "low", LEVELS)) == 3


def test_relative_change_interval():
    clusters = np.repeat(np.arange(20), 5)
    rng = np.random.default_rng(1)
    b = rng.uniform(1, 2, size=100)
    point, low, high = relative_change_ci(b * 0.8, b, clusters)
    assert point == pytest.approx(-0.2) and low == pytest.approx(-0.2) and high == pytest.approx(-0.2)
    noisy = b * rng.uniform(0.5, 1.5, size=100)
    first, second = relative_change_ci(noisy, b, clusters, seed=3), relative_change_ci(noisy, b, clusters, seed=3)
    assert first == second and first[1] <= first[0] <= first[2] and first[1] < first[2]


def test_calibration_without_in_stock_days_is_undefined():
    outcomes = OUTCOMES.assign(status="unknown")
    result = calibration(QUANTILES, outcomes, ["low", "high"], LEVELS)
    assert result[["low", "high"]].isna().all().all()


@pytest.mark.parametrize("a, b, clusters", [([], [], []), ([0.0], [0.0], ["P"]), ([1.0], [0.0], ["P"])])
def test_relative_change_without_a_positive_baseline_is_undefined(a, b, clusters):
    assert np.isnan(relative_change_ci(a, b, clusters)).all()


def test_relative_change_does_not_discard_zero_denominator_bootstrap_samples():
    point, low, high = relative_change_ci([0.0, 1.0], [0.0, 2.0], ["P", "Q"], n_boot=100)
    assert point == -.5 and np.isnan(low) and np.isnan(high)


def test_observed_as_labels_undoes_recovery():
    recovered = pd.DataFrame({"observed_qty": [3.0, 4.0], "recovered_qty": pd.array([5.0, pd.NA], dtype="Float64")})
    assert observed_as_labels(recovered)["recovered_qty"].tolist() == [3.0, 4.0]


def test_seasonal_naive_by_hand():
    dates = pd.date_range("2026-01-01", periods=10)
    daily = pd.DataFrame({"product_code": "X", "date": dates, "sale_qty": np.arange(1.0, 11.0), "quantity_unit": "kg"})
    points = seasonal_naive(daily.drop(index=2)).set_index("date")["point"]  # Jan 3 missing
    assert np.isnan(points[pd.Timestamp("2026-01-07")])
    assert points[pd.Timestamp("2026-01-08")] == 1.0
    assert np.isnan(points[pd.Timestamp("2026-01-10")])  # Jan 3 has no row
    assert points[pd.Timestamp("2026-01-11")] == 4.0  # day after the last one


def test_seasonal_baseline_backtest_passes_cut_future_and_converts_to_long():
    daily, hourly = to_working_tables(make_csv_frame(days=40))
    config = BaselineConfig(window_days=7, min_error_days=5, quantile_levels=LEVELS)

    def seasonal(d, h):
        return rolling_backtest(d, h, d["date"].unique(), config, point=seasonal_naive)

    assert check_cut_future(seasonal, daily, hourly, pd.Timestamp("2026-01-25"), date_column="target_date") > 0
    results = seasonal(daily, hourly)
    table = backtest_to_long(results, "same_weekday", LEVELS)
    assert len(table) == int(results["reason"].isna().sum()) * len(LEVELS)
    assert set(table["quantile_level"]) == set(LEVELS)
