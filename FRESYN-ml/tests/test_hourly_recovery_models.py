import pandas as pd
import pytest
from synthetic import make_csv_frame

from fresyn_ml.data import to_working_tables
from fresyn_ml.recovery.hourly_models import recover_hourly_model

METHODS = ("hourly_lightgbm", "dlinear_adapted")
KEYS = ["product_code", "date"]


@pytest.mark.parametrize("method", METHODS)
def test_hourly_model_uses_no_labels_from_target_week_or_stockout_hours(method):
    daily, hourly = to_working_tables(make_csv_frame())
    target_date = pd.Timestamp("2026-01-15")
    week = pd.Timestamp("2026-01-12")
    key = ("OUT", target_date)
    expected = recover_hourly_model(daily, hourly, method).set_index(KEYS)
    assert expected.loc[key, "method"] == method
    assert expected.loc[key, "recovered_qty"] > expected.loc[key, "observed_qty"]

    cutoff = daily["date"].le(target_date)
    cropped = recover_hourly_model(daily[cutoff], hourly[hourly["date"].le(target_date)], method)
    cropped = cropped.set_index(KEYS)
    pd.testing.assert_frame_equal(cropped, expected.loc[cropped.index])

    changed = hourly.copy()
    day = changed["product_code"].eq("OUT") & changed["date"].eq(target_date)
    censored_hours = changed["hour"].between(6, 21) & changed["is_stockout"].eq(True).fillna(False)
    # Poison censored historical sales, hidden target values, and other days in
    # the target week. None supplies an input or a training label for this key.
    changed.loc[(changed["date"].lt(week) & censored_hours) | (day & censored_hours)
                | (changed["date"].ge(week) & ~day), "sale_qty"] = 1e6
    actual = recover_hourly_model(daily, changed, method).set_index(KEYS)
    pd.testing.assert_series_equal(actual.loc[key], expected.loc[key])


@pytest.mark.parametrize("method", METHODS)
def test_hourly_model_preserves_observed_days_and_missing_results(method):
    daily, hourly = to_working_tables(make_csv_frame())
    first = hourly["date"].eq(pd.Timestamp("2026-01-01")) & hourly["product_code"].eq("OUT")
    hourly.loc[first & hourly["hour"].eq(14), "is_stockout"] = True
    result = recover_hourly_model(daily, hourly, method).set_index(KEYS)
    in_stock = result["is_censored"].eq(False).fillna(False)
    known = result["recovered_qty"].notna()
    assert (result.loc[in_stock, "recovered_qty"] == result.loc[in_stock, "observed_qty"]).all()
    assert (result.loc[known, "recovered_qty"] >= result.loc[known, "observed_qty"]).all()
    assert result.loc[("OUT", pd.Timestamp("2026-01-01")), "method"] == "not_recovered"
    unknown = result["is_censored"].isna()
    assert unknown.any()
    assert result.loc[unknown, "recovered_qty"].isna().all()
