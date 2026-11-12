import numpy as np
import pandas as pd
import pytest
from synthetic import make_csv_frame

from fresyn_ml.data import to_working_tables
from fresyn_ml.evaluation import (
    BaselineConfig,
    forecast_for_day,
    load_baseline_config,
    load_cost_scenarios,
    rolling_backtest,
    stock_status,
    summarize,
)
from fresyn_ml.evaluation.backtest import level_column
from fresyn_ml.forecast import moving_average

LEVELS = (0.1, 0.25, 0.5, 0.75, 0.9)
CONFIG = BaselineConfig(window_days=7, min_error_days=5, quantile_levels=LEVELS)
DAY = pd.Timedelta(days=1)


def tables(days: int = 40):
    return to_working_tables(make_csv_frame(days=days))


def series(values, start="2026-01-01", product="X"):
    dates = pd.date_range(start, periods=len(values))
    return pd.DataFrame({"product_code": product, "date": dates, "sale_qty": np.asarray(values, float), "quantity_unit": "kg"})


def test_config_files_load():
    config = load_baseline_config()
    assert config.window_days == 7
    assert 0.5 in config.quantile_levels
    assert config.quantile_levels == tuple(sorted(config.quantile_levels))
    assert {s["name"] for s in load_cost_scenarios()} >= {"alpha_0.5"}


def test_moving_average_by_hand():
    daily = series(range(1, 11))  # 1..10 on Jan 1..10
    points = moving_average(daily).set_index("date")["point"]
    assert np.isnan(points[pd.Timestamp("2026-01-07")])  # only 6 days before
    assert points[pd.Timestamp("2026-01-08")] == pytest.approx(4.0)  # mean 1..7
    assert points[pd.Timestamp("2026-01-11")] == pytest.approx(7.0)  # day after last: mean 4..10


def test_missing_day_in_window_gives_no_point():
    daily = series(range(1, 16)).drop(index=4)  # Jan 5 missing, data to Jan 15
    points = moving_average(daily).set_index("date")["point"]
    for day in pd.date_range("2026-01-06", "2026-01-12"):  # windows containing Jan 5
        assert np.isnan(points[day])
    assert points[pd.Timestamp("2026-01-13")] == pytest.approx(np.mean(range(6, 13)))


def naive_forecast(daily, status, product, target, config):
    """Independent loop implementation of Phuong-phap-co-so, steps 1-4."""
    rows = daily[daily["product_code"] == product].set_index("date")
    known = status[daily["product_code"] == product].set_axis(rows.index)

    def point(day):
        window = [day - k * DAY for k in range(1, config.window_days + 1)]
        if any(d not in rows.index or d >= target for d in window):
            return np.nan
        return float(np.mean([rows.loc[d, "sale_qty"] for d in window]))

    errors = [
        rows.loc[d, "sale_qty"] - point(d)
        for d in rows.index
        if d < target and known[d] == "in_stock" and not np.isnan(point(d))
    ]
    p = point(target)
    if np.isnan(p) or len(errors) < config.min_error_days:
        return p, len(errors), None
    return p, len(errors), [max(0.0, p + q) for q in np.quantile(errors, config.quantile_levels)]


@pytest.mark.parametrize("product", ["FULL", "OUT", "BLIND"])
def test_matches_independent_implementation(product):
    daily, hourly = tables()
    status = stock_status(daily, hourly)
    target = pd.Timestamp("2026-02-05")
    got = forecast_for_day(daily, hourly, target, CONFIG).set_index("product_code").loc[product]
    point, count, quantiles = naive_forecast(daily, status, product, target, CONFIG)
    assert got["point"] == pytest.approx(point)
    assert got["error_days"] == count
    assert [got[level_column(level)] for level in LEVELS] == pytest.approx(quantiles)


def test_stockout_day_never_enters_the_error_set():
    daily, hourly = tables()
    target = pd.Timestamp("2026-02-05")
    # OUT stocks out on Feb 4 = T-1. Its sales feed p(T) but, as a stockout day, must
    # not feed e(T-1); so the quantile offsets q - p(T) must not move when it changes.
    hit = (daily["product_code"] == "OUT") & (daily["date"] == target - DAY)
    assert stock_status(daily, hourly)[hit].eq("stockout").all()
    changed = daily.copy()
    changed.loc[hit, "sale_qty"] = 1e3
    columns = [level_column(level) for level in LEVELS]
    before = forecast_for_day(daily, hourly, target, CONFIG).set_index("product_code").loc["OUT"]
    after = forecast_for_day(changed, hourly, target, CONFIG).set_index("product_code").loc["OUT"]
    assert after["point"] != pytest.approx(before["point"])
    assert after["error_days"] == before["error_days"]
    assert (after[columns] - after["point"]).tolist() == pytest.approx((before[columns] - before["point"]).tolist())
    full = forecast_for_day(daily, hourly, target, CONFIG).set_index("product_code")
    assert full.loc["OUT", "error_days"] < full.loc["FULL", "error_days"]


def test_future_data_does_not_change_forecast_for_t():
    daily, hourly = tables()
    target = pd.Timestamp("2026-01-25")
    before = forecast_for_day(daily, hourly, target, CONFIG)

    future = daily["date"] >= target
    tampered = daily.copy()
    tampered.loc[future, "sale_qty"] *= 100
    tampered = tampered.drop(index=tampered[future & (tampered["product_code"] == "BLIND")].index)
    tampered_hourly = hourly.copy()
    tampered_hourly.loc[tampered_hourly["date"] >= target, "is_stockout"] = True
    extra = daily[daily["date"] == daily["date"].max()].assign(date=lambda f: f["date"] + 30 * DAY, sale_qty=999.0)
    tampered = pd.concat([tampered, extra], ignore_index=True)

    after = forecast_for_day(tampered, tampered_hourly, target, CONFIG)
    pd.testing.assert_frame_equal(before, after)


def test_rolling_backtest_forecasts_ignore_later_days():
    daily, hourly = tables()
    days = pd.date_range("2026-02-03", "2026-02-09")
    full = rolling_backtest(daily, hourly, days, CONFIG)
    cut = pd.Timestamp("2026-02-06")
    shorter = rolling_backtest(daily[daily["date"] < cut], hourly[hourly["date"] < cut], days[days < cut], CONFIG)
    columns = ["product_code", "target_date", "point", "error_days", "reason"] + [level_column(l) for l in LEVELS]
    pd.testing.assert_frame_equal(full[full["target_date"] < cut][columns].reset_index(drop=True), shorter[columns])


def test_reasons_when_result_is_empty():
    daily, hourly = tables(days=20)
    strict = BaselineConfig(7, 50, LEVELS)
    result = forecast_for_day(daily, hourly, pd.Timestamp("2026-01-20"), strict)
    assert set(result["reason"]) == {"insufficient_error_days"}
    assert result[[level_column(l) for l in LEVELS]].isna().all().all()
    early = forecast_for_day(daily, hourly, pd.Timestamp("2026-01-05"), CONFIG)
    assert set(early["reason"]) == {"missing_point_forecast"}


def test_product_without_history_is_counted_as_missing():
    daily, hourly = tables()
    new = series([5.0], start="2026-02-05", product="NEW")
    daily = pd.concat([daily, new], ignore_index=True)
    result = rolling_backtest(daily, hourly, [pd.Timestamp("2026-02-05")], CONFIG)
    assert result.set_index("product_code").loc["NEW", "reason"] == "no_history"
    summary = summarize(result, CONFIG, [])
    assert summary["pairs_with_result"] + sum(summary["missing_reasons"].values()) == summary["pairs_total"] == 4


def test_duplicated_hour_cannot_hide_a_missing_hour():
    daily, hourly = tables(days=2)
    day = (hourly["product_code"] == "FULL") & (hourly["date"] == pd.Timestamp("2026-01-01"))
    tampered = hourly.drop(index=hourly[day & (hourly["hour"] == 21)].index)
    tampered = pd.concat([tampered, hourly[day & (hourly["hour"] == 6)]], ignore_index=True)
    status = stock_status(daily, tampered)
    first = (daily["product_code"] == "FULL") & (daily["date"] == pd.Timestamp("2026-01-01"))
    assert status[first].eq("unknown").all()


def test_duplicate_daily_rows_are_rejected():
    daily, hourly = tables()
    twice = pd.concat([daily, daily.tail(1)], ignore_index=True)
    with pytest.raises(ValueError, match="one row per"):
        rolling_backtest(twice, hourly, [daily["date"].max()], CONFIG)


def test_partial_quantile_row_is_not_a_result():
    daily, hourly = tables()
    result = rolling_backtest(daily, hourly, pd.date_range("2026-02-03", "2026-02-09"), CONFIG)
    complete = summarize(result, CONFIG, [])["pairs_with_result"]
    result.loc[result["reason"].isna().idxmax(), level_column(0.1)] = np.nan
    assert summarize(result, CONFIG, [])["pairs_with_result"] == complete - 1


def test_quantiles_non_negative_and_increasing():
    daily, hourly = tables()
    result = rolling_backtest(daily, hourly, pd.date_range("2026-02-03", "2026-02-09"), CONFIG)
    values = result[[level_column(l) for l in LEVELS]].dropna().to_numpy()
    assert len(values) > 0
    assert (values >= 0).all()
    assert (np.diff(values, axis=1) >= 0).all()


def test_two_runs_give_identical_summary():
    daily, hourly = tables()
    days = pd.date_range("2026-02-03", "2026-02-09")
    scenarios = [{"name": "even", "cost_over": 1, "cost_under": 1}]
    first = summarize(rolling_backtest(daily, hourly, days, CONFIG), CONFIG, scenarios)
    second = summarize(rolling_backtest(daily, hourly, days, CONFIG), CONFIG, scenarios)
    assert first == second
    assert first["pairs_total"] == 21
    assert first["pairs_with_result"] + sum(first["missing_reasons"].values()) == 21
    assert first["pairs_scored_in_stock"] <= first["pairs_with_result"]


def test_level_columns_stay_distinct_beyond_two_decimals():
    assert level_column(0.1) == "q0.1"
    assert len({level_column(l) for l in (0.1, 0.105, 0.11, 0.123456)}) == 4
