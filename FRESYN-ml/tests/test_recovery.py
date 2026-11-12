import numpy as np
import pandas as pd
import pytest
from synthetic import make_csv_frame

from fresyn_ml.data import to_working_tables
from fresyn_ml.evaluation import check_cut_future, simulate_stockouts
from fresyn_ml.recovery import RecoveryConfig, load_recovery_config, recover_demand

CONFIG = RecoveryConfig(min_available_share=0.2, min_profile_days=7)
START = pd.Timestamp("2026-03-01")


def build(days):
    """``days`` is a list of (product, day offset, 24 hourly sales or None, 24 flags)."""
    daily, hourly = [], []
    for product, offset, sales, flags in days:
        date = START + pd.Timedelta(days=offset)
        values = [np.nan] * 24 if sales is None else list(sales)
        daily.append({"product_code": product, "date": date, "sale_qty": float(np.nansum(values)), "quantity_unit": "bag"})
        for hour in range(24):
            hourly.append({"product_code": product, "date": date, "hour": hour, "sale_qty": values[hour], "is_stockout": flags[hour]})
    daily = pd.DataFrame(daily)
    hourly = pd.DataFrame(hourly).astype({"is_stockout": "boolean"})
    hourly["in_selling_hours"] = hourly["hour"].between(6, 21)
    return daily, hourly


def flags(out_hours=(), unknown_hours=()):
    return [None if h in unknown_hours else (h in out_hours) for h in range(24)]


def hours(per_hour):
    """24 sales from ``{hour: value}``; other hours 0."""
    return [float(per_hour.get(h, 0.0)) for h in range(24)]


# Example 1 profile: hours 6-15 hold 75% of the day, 16-21 hold 25%.
PROFILE_1 = hours({**{h: 3.0 for h in range(6, 16)}, **{h: 10 / 6 for h in range(16, 22)}})
# Example 2 profile: 10-12 hold 8%, 19-21 hold 12%, the other ten selling hours 80%.
PROFILE_2 = hours({h: (8 / 3 if h in (10, 11, 12) else 4.0 if h in (19, 20, 21) else 8.0) for h in range(6, 22)})


def history(profile, n=7, product="VEG"):
    return [(product, day, profile, flags()) for day in range(n)]


def result_for(daily, hourly, product="VEG", offset=7):
    result = recover_demand(daily, hourly, CONFIG)
    return result.set_index(["product_code", "date"]).loc[(product, START + pd.Timedelta(days=offset))]


def test_config_loads():
    config = load_recovery_config()
    assert 0 < config.min_available_share <= 1 and config.min_profile_days >= 1


def test_example_1_stockout_from_16h_gives_40():
    target = hours({h: 3.0 for h in range(6, 16)})  # 30 bags, then out from 16:00
    daily, hourly = build(history(PROFILE_1) + [("VEG", 7, target, flags(out_hours=range(16, 22)))])
    row = result_for(daily, hourly)
    assert row["observed_qty"] == pytest.approx(30)
    assert row["recovered_qty"] == pytest.approx(40)
    assert bool(row["is_censored"])
    assert row["method"] == "hourly_profile" and row["warnings"] == []


def test_example_2_intermittent_stockout_gives_40():
    out = (10, 11, 12, 19, 20, 21)
    target = hours({h: 3.2 for h in range(6, 22) if h not in out})  # 32 bags in in-stock hours
    daily, hourly = build(history(PROFILE_2) + [("VEG", 7, target, flags(out_hours=out))])
    assert result_for(daily, hourly)["recovered_qty"] == pytest.approx(40)


def test_in_stock_day_keeps_observed():
    daily, hourly = build(history(PROFILE_1, n=8))
    row = result_for(daily, hourly)
    assert row["recovered_qty"] == pytest.approx(row["observed_qty"])
    assert row["is_censored"] == False  # noqa: E712
    assert row["method"] == "observed"


def test_sales_in_a_stockout_hour_and_outside_window_count():
    # Sold 30 before 16:00, 2 more during the 16:00 stock-out hour, 1 at 23:00 (outside window).
    target = hours({**{h: 3.0 for h in range(6, 16)}, 16: 2.0, 23: 1.0})
    daily, hourly = build(history(PROFILE_1) + [("VEG", 7, target, flags(out_hours=range(16, 22)))])
    row = result_for(daily, hourly)
    assert row["observed_qty"] == pytest.approx(33)
    assert row["recovered_qty"] == pytest.approx(40 + 1)  # window estimate + outside sales


def test_recovered_never_below_observed():
    # Strong sales in the stock-out hour make the estimate fall under observed; floor applies.
    # In stock 06-09 (30% of the profile) selling 0.4, then 30 sold in the 10:00 stock-out hour:
    # the estimate 0.4 / 0.3 is far below observed 30.4.
    target = hours({6: 0.1, 7: 0.1, 8: 0.1, 9: 0.1, 10: 30.0})
    daily, hourly = build(history(PROFILE_1) + [("VEG", 7, target, flags(out_hours=range(10, 22)))])
    row = result_for(daily, hourly)
    assert row["method"] == "hourly_profile"
    assert row["recovered_qty"] == pytest.approx(row["observed_qty"]) == pytest.approx(30.4)
    synthetic = recover_demand(*to_working_tables(make_csv_frame(days=40)), CONFIG)
    known = synthetic["recovered_qty"].notna()
    assert (synthetic.loc[known, "recovered_qty"] >= synthetic.loc[known, "observed_qty"] - 1e-12).all()


def test_too_small_in_stock_share_is_unrecoverable():
    target = hours({6: 3.0})  # only 06:00 in stock: 3/40 = 7.5% of the profile
    daily, hourly = build(history(PROFILE_1) + [("VEG", 7, target, flags(out_hours=range(7, 22)))])
    row = result_for(daily, hourly)
    assert pd.isna(row["recovered_qty"])
    assert row["is_censored"] == True  # noqa: E712
    assert row["warnings"] == ["unrecoverable_day"]


def test_short_product_history_uses_store_profile():
    target = hours({h: 3.0 for h in range(6, 16)})
    days = history(PROFILE_1, product="OTHER") + [("VEG", 7, target, flags(out_hours=range(16, 22)))]
    daily, hourly = build(days)
    row = result_for(daily, hourly)
    assert row["method"] == "hourly_profile_shared"
    assert row["warnings"] == ["shared_profile"]
    assert row["recovered_qty"] == pytest.approx(40)


def test_no_earlier_in_stock_day_anywhere_is_unrecoverable():
    target = hours({h: 3.0 for h in range(6, 16)})
    daily, hourly = build([("VEG", 0, target, flags(out_hours=range(16, 22)))])
    row = result_for(daily, hourly, offset=0)
    assert pd.isna(row["recovered_qty"])
    assert row["warnings"] == ["unrecoverable_day"]


def test_unknown_flags_without_stockout_mean_unknown():
    daily, hourly = build(history(PROFILE_1) + [("VEG", 7, PROFILE_1, flags(unknown_hours=(9,)))])
    row = result_for(daily, hourly)
    assert pd.isna(row["is_censored"]) and pd.isna(row["recovered_qty"])
    assert row["warnings"] == ["missing_stockout_signal"]


def test_daily_only_file_has_no_recovery():
    daily, hourly = to_working_tables(make_csv_frame(days=10, with_hourly=False))
    result = recover_demand(daily, hourly, CONFIG)
    assert len(result) == len(daily)
    assert result["recovered_qty"].isna().all() and result["is_censored"].isna().all()
    assert set(map(tuple, result["warnings"])) == {("missing_stockout_signal",)}


def test_flags_without_hourly_sales_warn_missing_hourly_sales():
    frame = make_csv_frame(days=10)
    frame = frame.drop(columns=[c for c in frame.columns if c.startswith("hour_sale_")])
    result = recover_demand(*to_working_tables(frame), CONFIG)
    out = result[result["is_censored"].fillna(False)]
    assert len(out) == 2  # OUT stocks out on days 5 and 10
    assert out["recovered_qty"].isna().all()
    assert set(map(tuple, out["warnings"])) == {("missing_hourly_sales",)}
    in_stock = result[result["method"] == "observed"]
    assert (in_stock["recovered_qty"] == in_stock["observed_qty"]).all()


def test_one_output_row_per_input_row_with_contract_columns():
    daily, hourly = to_working_tables(make_csv_frame(days=20))
    result = recover_demand(daily, hourly, CONFIG)
    assert list(result.columns) == ["product_code", "date", "observed_qty", "recovered_qty", "is_censored", "method", "warnings"]
    assert len(result) == len(daily)
    assert not result.duplicated(["product_code", "date"]).any()


@pytest.mark.parametrize("cut", ["2026-01-08", "2026-01-15", "2026-02-01"])
def test_cut_future(cut):
    daily, hourly = to_working_tables(make_csv_frame(days=40))
    simulated = simulate_stockouts(daily, hourly, seed=2, n_days=30)[:2]
    compared = check_cut_future(lambda d, h: recover_demand(d, h, CONFIG), *simulated, pd.Timestamp(cut))
    assert compared > 0

