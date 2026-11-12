import math

import pandas as pd
import pytest
from synthetic import make_csv_frame

from fresyn_ml.data import to_working_tables
from fresyn_ml.evaluation import bias, in_stock_mask, mae, split_by_time, wape

# Hand example: actual sum is 60; errors f - a are +2, -5, +10.
ACTUAL = [10, 20, 30]
FORECAST = [12, 15, 40]  # errors +2, -5, +10 -> abs sum 17, signed sum +7


def test_mae_by_hand():
    assert mae(ACTUAL, FORECAST) == pytest.approx(17 / 3)


def test_wape_by_hand():
    assert wape(ACTUAL, FORECAST) == pytest.approx(17 / 60)


def test_bias_sign_positive_when_over_forecast():
    assert bias(ACTUAL, FORECAST) == pytest.approx(7 / 60)
    assert bias([10, 10], [5, 5]) == pytest.approx(-0.5)


def test_zero_actual_total_is_nan_not_zero():
    assert math.isnan(wape([0, 0], [1, 2]))
    assert math.isnan(bias([0, 0], [1, 2]))
    assert mae([0, 0], [1, 3]) == 2.0


def test_empty_input_and_bad_input():
    assert math.isnan(mae([], []))
    with pytest.raises(ValueError, match="same shape"):
        mae([1, 2], [1])
    with pytest.raises(ValueError, match="NaN"):
        wape([1, float("nan")], [1, 1])


def working(days: int = 30):
    return to_working_tables(make_csv_frame(days=days))


def test_mask_excludes_stockout_and_unknown_days():
    daily, hourly = working()
    mask = in_stock_mask(daily, hourly)
    keyed = daily.assign(ok=mask.to_numpy())
    out = keyed[keyed["product_code"] == "OUT"].set_index("date")["ok"]
    assert not out[pd.Timestamp("2026-01-05")]  # stocked out from hour 14
    assert out[pd.Timestamp("2026-01-01")]
    blind = keyed[keyed["product_code"] == "BLIND"].set_index("date")["ok"]
    assert not blind[pd.Timestamp("2026-01-03")]  # flags unknown
    assert blind[pd.Timestamp("2026-01-01")]
    assert keyed[keyed["product_code"] == "FULL"]["ok"].all()
    assert mask.sum() == 30 + 24 + 20  # FULL + OUT (30 - 6 days) + BLIND (30 - 10 days)


def test_mask_all_false_without_hourly():
    daily, hourly = to_working_tables(make_csv_frame(days=5, with_hourly=False))
    assert not in_stock_mask(daily, hourly).any()


def test_split_has_90_and_7_days_without_overlap():
    daily, _ = working(days=100)
    train, evaluation = split_by_time(daily)
    assert train["date"].nunique() == 90
    assert evaluation["date"].nunique() == 7
    assert train["date"].max() < evaluation["date"].min()
    assert evaluation["date"].max() == daily["date"].max()
    assert (evaluation["date"].min() - train["date"].max()).days == 1


def test_split_exact_length_and_too_short():
    daily, _ = working(days=97)
    train, evaluation = split_by_time(daily)
    assert train["date"].min() == daily["date"].min()
    assert len(train) + len(evaluation) == len(daily)
    short, _ = working(days=96)
    with pytest.raises(ValueError, match="need data from"):
        split_by_time(short)
