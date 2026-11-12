import math

import pandas as pd
import pytest
from synthetic import make_csv_frame

from fresyn_ml.data import to_working_tables
from fresyn_ml.evaluation import check_cut_future, simulate_stockouts
from fresyn_ml.features import build_features, demand_labels, load_feature_config
from fresyn_ml.recovery import load_recovery_config, recover_demand

CONFIG = load_feature_config()
RECOVERY = load_recovery_config()
START = pd.Timestamp("2026-03-02")  # a Monday
DAY = pd.Timedelta(days=1)


def hand_tables(drop=()):
    """15 days of product P, label = day index + 1, except:
    idx 9 stocked out 3 hours, recovered 20 (observed 10); idx 11 status unknown, label = observed 12;
    idx 12 stocked out but unrecoverable, no label."""
    recovered, hourly = [], []
    for idx in range(15):
        if idx in drop:
            continue
        date = START + idx * DAY
        censored, rec, out = False, float(idx + 1), 0
        if idx == 9:
            censored, rec, out = True, 20.0, 3
        elif idx == 11:
            censored, rec = pd.NA, None
        elif idx == 12:
            censored, rec, out = True, None, 15
        recovered.append({"product_code": "P", "date": date, "observed_qty": float(idx + 1), "recovered_qty": rec,
                          "is_censored": censored, "method": "x", "warnings": []})
        for hour in range(24):
            flag = pd.NA if censored is pd.NA else (6 <= hour < 6 + out)
            hourly.append({"product_code": "P", "date": date, "hour": hour, "sale_qty": 0.0, "is_stockout": flag})
    recovered = pd.DataFrame(recovered).astype({"recovered_qty": "Float64", "is_censored": "boolean"})
    hourly = pd.DataFrame(hourly).astype({"is_stockout": "boolean"})
    return recovered, hourly


def row(features, idx):
    return features.set_index("date").loc[START + idx * DAY]


def test_columns_follow_config_order():
    features = build_features(*hand_tables(), CONFIG)
    assert list(features.columns) == ["product_code", "date", *CONFIG.columns]
    assert features["date"].max() == START + 15 * DAY  # tomorrow is included


def test_labels_use_recovered_demand():
    labels = demand_labels(hand_tables()[0]).set_index("date")["label"]
    assert labels[START + 9 * DAY] == 20.0  # recovered, not observed 10
    assert labels[START + 11 * DAY] == 12.0  # unknown status: observed
    assert START + 12 * DAY not in labels.index  # unrecoverable: no label


def test_hand_example_for_tomorrow():
    t = row(build_features(*hand_tables(), CONFIG), 15)
    assert t["lag_1"] == 15.0
    assert t["lag_7"] == 9.0
    assert t["mean_7"] == pytest.approx((9 + 20 + 11 + 12 + 14 + 15) / 6)  # idx 12 has no label
    assert t["mean_14"] == pytest.approx((2 + 3 + 4 + 5 + 6 + 7 + 8 + 9 + 20 + 11 + 12 + 14 + 15) / 13)
    assert t["label_days_14"] == 13
    assert t["stockout_hours_lag_1"] == 0.0
    assert t["stockout_rate_7"] == pytest.approx(2 / 6)  # idx 9 and 12 out of 6 known days (idx 11 unknown)
    assert t["day_of_week"] == 1 and t["is_weekend"] == 0  # Tuesday 17/03/2026
    assert t["promo_planned"] == 0
    assert t["product"] == "P"


def test_stockout_hours_lag_1_by_status():
    features = build_features(*hand_tables(), CONFIG)
    assert row(features, 10)["stockout_hours_lag_1"] == 3.0  # day 9 stocked out 3 selling hours
    assert math.isnan(row(features, 12)["stockout_hours_lag_1"])  # day 11 status unknown
    assert row(features, 13)["stockout_hours_lag_1"] == 15.0
    assert row(features, 6)["is_weekend"] == 1 and row(features, 6)["day_of_week"] == 6


@pytest.mark.parametrize("missing", ["null", "absent"])
def test_stockout_hours_with_partial_flags_stay_unknown(missing):
    recovered, hourly = hand_tables()
    last_hour = (hourly["date"] == START + 9 * DAY) & (hourly["hour"] == 21)
    if missing == "null":
        hourly.loc[last_hour, "is_stockout"] = pd.NA
    else:
        hourly = hourly[~last_hour]
    target = row(build_features(recovered, hourly, CONFIG, (6, 21)), 10)
    assert math.isnan(target["stockout_hours_lag_1"])
    # At least one known True still proves that the day had a stock-out.
    assert target["stockout_rate_7"] == pytest.approx(1 / 7)


def test_missing_flags_outside_selling_hours_do_not_hide_known_count():
    recovered, hourly = hand_tables()
    hourly.loc[hourly["hour"] == 0, "is_stockout"] = pd.NA
    assert row(build_features(recovered, hourly, CONFIG, (6, 21)), 10)["stockout_hours_lag_1"] == 3


def test_short_history_is_marked_not_invented():
    features = build_features(*hand_tables(), CONFIG)
    first = row(features, 0)
    for column in ("lag_1", "lag_7", "mean_7", "mean_14", "stockout_hours_lag_1", "stockout_rate_7"):
        assert math.isnan(first[column])
    assert first["label_days_14"] == 0
    assert math.isnan(row(features, 3)["mean_7"])  # 3 labels < min 4
    assert row(features, 4)["mean_7"] == pytest.approx(2.5)  # labels 1..4
    assert math.isnan(row(features, 6)["mean_14"]) and row(features, 7)["mean_14"] == pytest.approx(4.0)


def test_missing_day_is_not_skipped_over():
    features = build_features(*hand_tables(drop=(13,)), CONFIG)
    t = row(features, 14)
    assert math.isnan(t["lag_1"])  # day 13 has no row: no stand-in from day 12 or 11
    assert t["label_days_14"] == 12  # idx 0..13 minus unlabelled 12 and missing 13
    assert row(features, 15)["lag_1"] == 15.0


def synthetic():
    daily, hourly = to_working_tables(make_csv_frame(days=40))
    return simulate_stockouts(daily, hourly, seed=4, n_days=20)[:2]


def pipeline_features(daily, hourly):
    return build_features(recover_demand(daily, hourly, RECOVERY), hourly, CONFIG)


@pytest.mark.parametrize("cut", ["2026-01-09", "2026-01-22", "2026-02-05"])
def test_cut_future_for_every_column(cut):
    assert check_cut_future(pipeline_features, *synthetic(), pd.Timestamp(cut)) > 0


@pytest.mark.parametrize("target", ["2026-01-09", "2026-01-22", "2026-02-09"])
def test_target_day_row_uses_only_earlier_days(target):
    """Stronger than cut-future: the row for T itself does not change when T and later go."""
    daily, hourly = synthetic()
    target = pd.Timestamp(target)
    full = pipeline_features(daily, hourly)
    past = pipeline_features(daily[daily["date"] < target], hourly[hourly["date"] < target])
    expected = full[full["date"] == target].reset_index(drop=True)
    got = past[past["date"] == target].reset_index(drop=True)
    assert len(got) == 3
    pd.testing.assert_frame_equal(got, expected, check_categorical=False)


def test_config_rejects_unknown_columns(tmp_path):
    bad = tmp_path / "model.yaml"
    bad.write_text("features:\n  columns: [lag_1, weather_today]\n  min_labels: {mean_7: 4, mean_14: 7}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="weather_today"):
        load_feature_config(bad)
