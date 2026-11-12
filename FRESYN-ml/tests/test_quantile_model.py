import json
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest
from synthetic import make_csv_frame

from fresyn_ml.data import to_working_tables
from fresyn_ml.features import demand_labels
from fresyn_ml.forecast import LightGBMQuantile, ModelMismatch, load_model_config
from fresyn_ml.pipeline import load_pipeline_config, run_pipeline
from fresyn_ml.recovery import load_recovery_config, recover_demand

LEVELS = (0.1, 0.5, 0.9)
FAST = replace(load_model_config(), num_boost_round=20)
HOURS = (6, 21)
DAY = pd.Timedelta(days=1)


def store(copies: int = 4, days: int = 40):
    """``copies`` x 3 synthetic products (different seeds), about ``copies * 3 * days`` rows."""
    frames = []
    for copy in range(copies):
        frame = make_csv_frame(days=days, seed=copy)
        frames.append(frame.assign(product_code=frame["product_code"] + f"_{copy}"))
    daily, hourly = to_working_tables(pd.concat(frames, ignore_index=True))
    return daily, hourly, recover_demand(daily, hourly, load_recovery_config())


def model():
    return LightGBMQuantile(HOURS, config=FAST)


def test_full_grid_non_negative_and_increasing():
    daily, hourly, recovered = store()
    last = daily["date"].max()
    targets = list(pd.date_range(last - 2 * DAY, last + DAY))
    out = model().forecast(recovered, hourly, last - 3 * DAY, targets, LEVELS)
    products = set(daily["product_code"])
    assert set(out) == {(p, t) for p in products for t in targets}  # every level for every product
    values = np.array(list(out.values()))
    assert values.shape[1] == len(LEVELS)
    assert (values >= 0).all() and (np.diff(values, axis=1) >= 0).all()


def test_forecast_for_t_ignores_data_from_t_on():
    daily, hourly, recovered = store()
    target = pd.Timestamp("2026-02-01")
    full = model().forecast(recovered, hourly, target - DAY, [target], LEVELS)
    past_daily, past_hourly = daily[daily["date"] < target], hourly[hourly["date"] < target]
    past = recover_demand(past_daily, past_hourly, load_recovery_config())
    short = model().forecast(past, past_hourly, target - DAY, [target], LEVELS)
    assert set(full) == set(short)
    for key in full:
        assert full[key] == pytest.approx(short[key], abs=0)


def test_two_trainings_give_identical_quantiles():
    daily, hourly, recovered = store()
    last = daily["date"].max()
    first = model().forecast(recovered, hourly, last, [last + DAY], LEVELS)
    second = model().forecast(recovered, hourly, last, [last + DAY], LEVELS)
    assert first == second


def test_save_then_load_gives_same_predictions(tmp_path):
    daily, hourly, recovered = store()
    last = daily["date"].max()
    trained = model()
    expected = trained.forecast(recovered, hourly, last, [last + DAY], LEVELS)
    trained.save(tmp_path / "run1", data_version="sha256:test")
    loaded = LightGBMQuantile.load(tmp_path / "run1", HOURS)
    from fresyn_ml.features import build_features

    rows = build_features(recovered, hourly, loaded.features, HOURS)
    rows = rows[rows["date"] == last + DAY]
    values, _ = loaded.predict(rows)
    got = {(p, d): list(v) for p, d, v in zip(rows["product_code"], rows["date"], values)}
    assert got == expected
    with pytest.raises(FileExistsError):
        trained.save(tmp_path / "run1", data_version="sha256:test")  # never overwrite a training


def test_load_rejects_a_different_feature_list(tmp_path):
    daily, hourly, recovered = store()
    trained = model()
    last = daily["date"].max()
    trained.forecast(recovered, hourly, last, [last + DAY], LEVELS)
    trained.save(tmp_path / "run", data_version="x")
    other = replace(trained.features, columns=trained.features.columns[:-1])
    with pytest.raises(ModelMismatch, match="differ"):
        LightGBMQuantile.load(tmp_path / "run", HOURS, features=other)


def test_training_uses_labelled_days_up_to_train_end_only():
    daily, hourly, recovered = store()
    train_end = pd.Timestamp("2026-01-30")
    m = model()
    m.forecast(recovered, hourly, train_end, [train_end + DAY], LEVELS)
    labels = demand_labels(recovered)
    assert m.stats["training_rows"] == int((labels["date"] <= train_end).sum())  # unrecoverable days excluded
    assert m.stats["train_dates"][1] == "2026-01-30"
    with pytest.raises(ValueError, match="after train_end"):
        m.forecast(recovered, hourly, train_end, [train_end], LEVELS)


def test_too_few_training_rows_falls_back():
    daily, hourly, recovered = store(copies=1, days=30)  # 90 rows < 300
    last = daily["date"].max()
    m = model()
    assert m.forecast(recovered, hourly, last, [last + DAY], LEVELS) == {}
    assert m.stats == {"training_rows": 90, "trained": False}


def test_untrained_model_cannot_create_an_artifact(tmp_path):
    directory = tmp_path / "untrained"
    with pytest.raises(ValueError, match="trained"):
        model().save(directory, data_version="x")
    assert not directory.exists()


def test_fallback_clears_previous_training_before_save(tmp_path):
    daily, hourly, recovered = store()
    m = model()
    last = daily["date"].max()
    assert m.forecast(recovered, hourly, last, [last + DAY], LEVELS)
    daily, hourly, recovered = store(copies=1, days=30)
    last = daily["date"].max()
    assert m.forecast(recovered, hourly, last, [last + DAY], LEVELS) == {}
    with pytest.raises(ValueError, match="trained"):
        m.save(tmp_path / "fallback", data_version="new-data")
    assert not m.models and not (tmp_path / "fallback").exists()


def test_failed_refit_cannot_save_partial_models_with_old_training_dates(tmp_path, monkeypatch):
    from fresyn_ml.forecast import quantile_model

    daily, hourly, recovered = store()
    m = model()
    last = daily["date"].max()
    m.forecast(recovered, hourly, last, [last + DAY], LEVELS)
    original, calls = quantile_model.lgb.train, []

    def fail_second(*args, **kwargs):
        calls.append(1)
        if len(calls) == 2:
            raise RuntimeError("training interrupted")
        return original(*args, **kwargs)

    monkeypatch.setattr(quantile_model.lgb, "train", fail_second)
    with pytest.raises(RuntimeError, match="interrupted"):
        m.forecast(recovered, hourly, last, [last + DAY], LEVELS)
    with pytest.raises(ValueError, match="trained"):
        m.save(tmp_path / "partial", data_version="new-data")
    assert not (tmp_path / "partial").exists()


@pytest.mark.parametrize("hours", [(7, 20), None])
def test_load_rejects_different_or_missing_selling_hours(tmp_path, hours):
    daily, hourly, recovered = store()
    m = model()
    last = daily["date"].max()
    m.forecast(recovered, hourly, last, [last + DAY], LEVELS)
    directory = m.save(tmp_path / "run", data_version="x")
    if hours is None:
        path = directory / "metadata.json"
        metadata = json.loads(path.read_text())
        metadata.pop("selling_hours", None)
        path.write_text(json.dumps(metadata))
    with pytest.raises(ModelMismatch, match="selling hours"):
        LightGBMQuantile.load(directory, hours or HOURS)


def test_pipeline_serves_model_b_with_unchanged_output_types():
    daily, hourly, _ = store()
    config = replace(load_pipeline_config(), quantile_levels=LEVELS)
    config = replace(config, baseline=replace(config.baseline, quantile_levels=LEVELS))
    result = run_pipeline(daily, hourly, config=config, primary=model())
    assert set(result.products["result_status"]) == {"available"}
    assert set(result.products["method"]) == {"lightgbm_quantile"}
    backtest = result.quantiles[result.quantiles["kind"] == "backtest"]
    assert {"lightgbm_quantile", "fallback_baseline", "moving_average_7"} <= set(backtest["method"])
    fits = result.metadata["model_b"]["fits"]
    assert fits["tomorrow"]["trained"] and fits["backtest"]["trained"]
    assert "crossing_rows" in fits["tomorrow"]
    assert result.metadata["libraries"]["lightgbm"] == "4.6.0"


def test_pipeline_default_falls_back_on_a_small_store():
    daily, hourly, _ = store(copies=1)
    result = run_pipeline(daily, hourly)  # default primary is LightGBM; 120 rows < 300
    assert set(result.products["result_status"]) == {"fallback"}
    assert all("short_history" in w for w in result.products["warnings"])


def test_load_rejects_different_feature_settings(tmp_path):
    daily, hourly, recovered = store()
    trained = model()
    last = daily["date"].max()
    trained.forecast(recovered, hourly, last, [last + DAY], LEVELS)
    trained.save(tmp_path / "run", data_version="x")
    other = replace(trained.features, min_labels={"mean_7": 7, "mean_14": 7})
    with pytest.raises(ModelMismatch, match="settings"):
        LightGBMQuantile.load(tmp_path / "run", HOURS, features=other)


def test_pipeline_backtest_with_trained_model_ignores_data_from_t_on():
    daily, hourly, _ = store()
    config = replace(load_pipeline_config(), quantile_levels=LEVELS)
    config = replace(config, baseline=replace(config.baseline, quantile_levels=LEVELS))
    cut = daily["date"].max() - 2 * DAY  # inside the 7 backtest days
    tampered_daily = daily.assign(sale_qty=np.where(daily["date"] >= cut, daily["sale_qty"] * 100, daily["sale_qty"]))
    tampered_hourly = hourly.assign(sale_qty=np.where(hourly["date"] >= cut, hourly["sale_qty"] * 100, hourly["sale_qty"]))

    def model_b_backtest(d, h):
        result = run_pipeline(d, h, config=config, primary=model())
        assert result.metadata["model_b"]["fits"]["backtest"]["trained"]
        q = result.quantiles
        return q[(q["kind"] == "backtest") & (q["method"] == "lightgbm_quantile") & (q["target_date"] < cut)]

    before, after = model_b_backtest(daily, hourly), model_b_backtest(tampered_daily, tampered_hourly)
    assert len(before) > 0
    pd.testing.assert_frame_equal(before.reset_index(drop=True), after.reset_index(drop=True))
