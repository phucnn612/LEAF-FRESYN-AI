import pandas as pd
import pytest
from synthetic import make_csv_frame

from fresyn_ml.data import to_working_tables
from fresyn_ml.evaluation import (
    BaselineConfig,
    check_cut_future,
    in_stock_mask,
    rolling_backtest,
    simulate_stockouts,
    stock_status,
)

CONFIG = BaselineConfig(window_days=7, min_error_days=5, quantile_levels=(0.1, 0.5, 0.9))
KEYS = ["product_code", "date"]


def tables(days: int = 30):
    return to_working_tables(make_csv_frame(days=days))


# --- simulated stock-outs -------------------------------------------------


def test_simulation_returns_requested_days_from_in_stock_candidates():
    daily, hourly = tables()
    _, _, truth = simulate_stockouts(daily, hourly, seed=1, n_days=10)
    assert len(truth) == 10
    assert not truth.duplicated(KEYS).any()
    in_stock = daily[in_stock_mask(daily, hourly).to_numpy()]
    assert pd.MultiIndex.from_frame(truth[KEYS]).isin(pd.MultiIndex.from_frame(in_stock[KEYS])).all()
    assert truth["cut_hour"].between(7, 21).all()


def test_all_candidates_by_default_and_bounds():
    daily, hourly = tables()
    _, _, truth = simulate_stockouts(daily, hourly, seed=0)
    assert len(truth) == 30 + 24 + 20  # FULL, OUT without its 6 stock-out days, BLIND without 10 unknown days
    with pytest.raises(ValueError, match="candidate days"):
        simulate_stockouts(daily, hourly, seed=0, n_days=75)


def test_hidden_sales_and_answer_match_original_data():
    daily, hourly = tables()
    daily_sim, hourly_sim, truth = simulate_stockouts(daily, hourly, seed=3, n_days=12)
    for row in truth.itertuples():
        day = (hourly["product_code"] == row.product_code) & (hourly["date"] == row.date)
        original = hourly[day].set_index("hour")
        simulated = hourly_sim[(hourly_sim["product_code"] == row.product_code) & (hourly_sim["date"] == row.date)].set_index("hour")
        before, after = original.index < row.cut_hour, original.index >= row.cut_hour
        assert (simulated.loc[after, "sale_qty"] == 0).all()
        assert simulated.loc[before, "sale_qty"].tolist() == original.loc[before, "sale_qty"].tolist()
        assert simulated.loc[row.cut_hour : 21, "is_stockout"].eq(True).all()
        assert simulated.loc[: row.cut_hour - 1, "is_stockout"].tolist() == original.loc[: row.cut_hour - 1, "is_stockout"].tolist()
        assert row.observed_qty == pytest.approx(original.loc[before, "sale_qty"].sum())
        assert row.true_qty == pytest.approx(daily.set_index(KEYS).loc[(row.product_code, row.date), "sale_qty"])
        assert daily_sim.set_index(KEYS).loc[(row.product_code, row.date), "sale_qty"] == pytest.approx(row.observed_qty)
        assert row.observed_qty <= row.true_qty


def test_simulated_days_read_as_stockouts_and_other_rows_unchanged():
    daily, hourly = tables()
    daily_sim, hourly_sim, truth = simulate_stockouts(daily, hourly, seed=5, n_days=8)
    status = stock_status(daily_sim, hourly_sim).set_axis(pd.MultiIndex.from_frame(daily_sim[KEYS]))
    chosen = pd.MultiIndex.from_frame(truth[KEYS])
    assert status[chosen].eq("stockout").all()
    untouched = ~pd.MultiIndex.from_frame(daily[KEYS]).isin(chosen)
    pd.testing.assert_frame_equal(daily_sim[untouched], daily[untouched])
    hours_untouched = ~pd.MultiIndex.from_frame(hourly[KEYS]).isin(chosen)
    pd.testing.assert_frame_equal(hourly_sim[hours_untouched], hourly[hours_untouched])


def test_seed_is_reproducible_and_inputs_are_not_modified():
    daily, hourly = tables()
    daily_copy, hourly_copy = daily.copy(), hourly.copy()
    first = simulate_stockouts(daily, hourly, seed=7, n_days=10)
    second = simulate_stockouts(daily, hourly, seed=7, n_days=10)
    for a, b in zip(first, second):
        pd.testing.assert_frame_equal(a, b)
    other = simulate_stockouts(daily, hourly, seed=8, n_days=10)[2]
    assert not other.equals(first[2])
    pd.testing.assert_frame_equal(daily, daily_copy)
    pd.testing.assert_frame_equal(hourly, hourly_copy)


def test_no_candidates_without_hourly_sales():
    frame = make_csv_frame(days=5)
    frame = frame.drop(columns=[c for c in frame.columns if c.startswith("hour_sale_")])
    daily, hourly = to_working_tables(frame)
    _, _, truth = simulate_stockouts(daily, hourly, seed=0)
    assert truth.empty


# --- cut-the-future check --------------------------------------------------


def baseline(daily, hourly):
    return rolling_backtest(daily, hourly, daily["date"].unique(), CONFIG)


@pytest.mark.parametrize("cut", ["2026-01-10", "2026-01-20", "2026-01-29"])
def test_baseline_passes_cut_future(cut):
    daily, hourly = tables()
    compared = check_cut_future(baseline, daily, hourly, pd.Timestamp(cut), date_column="target_date")
    assert compared > 0


def test_check_catches_a_full_period_mean():
    daily, hourly = tables()

    def leaky(daily, hourly):
        mean = daily.groupby("product_code")["sale_qty"].transform("mean")
        return daily[KEYS].assign(forecast=mean)

    with pytest.raises(AssertionError, match="changed when later data was removed"):
        check_cut_future(leaky, daily, hourly, pd.Timestamp("2026-01-20"))


def test_check_catches_a_forecast_that_peeks_one_day_ahead():
    daily, hourly = tables()

    def peeks(daily, hourly):
        ordered = daily.sort_values(KEYS)
        return ordered[KEYS].assign(forecast=ordered.groupby("product_code")["sale_qty"].shift(-1))

    with pytest.raises(AssertionError):
        check_cut_future(peeks, daily, hourly, pd.Timestamp("2026-01-20"))


def test_check_refuses_to_pass_vacuously():
    daily, hourly = tables()
    with pytest.raises(AssertionError, match="prove nothing"):
        check_cut_future(baseline, daily, hourly, daily["date"].min(), date_column="target_date")
