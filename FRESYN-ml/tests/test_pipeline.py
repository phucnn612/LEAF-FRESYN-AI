import json
from dataclasses import replace

import pandas as pd
import pytest
from synthetic import make_csv_frame

from fresyn_ml.data import to_working_tables
from fresyn_ml.evaluation import check_cut_future
from fresyn_ml.pipeline import (
    PipelineOutputError,
    load_pipeline_config,
    run_pipeline,
    select_primary,
    validate_output,
)

CONFIG = load_pipeline_config()
GRID = list(CONFIG.quantile_levels)
DAY = pd.Timedelta(days=1)


def tables(days: int = 40, with_hourly: bool = True):
    return to_working_tables(make_csv_frame(days=days, with_hourly=with_hourly))


class Stub:
    """Primary method stand-in: forecasts only ``products``, constant quantiles."""

    method = "stub_quantile"

    def __init__(self, products=("FULL",)):
        self.products = products
        self.calls = []

    def forecast(self, recovered, hourly, train_end, targets, levels):
        self.calls.append((train_end, list(targets)))
        known = set(recovered["product_code"])
        return {(p, t): [10.0 + i for i in range(len(levels))] for p in self.products if p in known for t in targets}

    def describe(self):
        return {"model": {"seed": 0}, "last_fit": {"trained": True}}


def by_product(result):
    return result.products.set_index("product_code")


def tomorrow(result, product):
    q = result.quantiles
    return q[(q["kind"] == "tomorrow") & (q["product_code"] == product)]


def test_end_to_end_on_synthetic_data():
    daily, hourly = tables()
    steps = []
    result = run_pipeline(daily, hourly, progress=steps.append)
    assert steps == ["recovery", "backtest", "forecast", "validate"]
    assert set(result.products["product_code"]) == {"FULL", "OUT", "BLIND"}
    assert set(result.products["result_status"]) == {"fallback"}
    date_max = daily["date"].max()
    for product in ("FULL", "OUT", "BLIND"):
        rows = tomorrow(result, product)
        assert list(rows["quantile_level"]) == GRID
        assert (rows["forecast_origin_date"] == date_max).all() and (rows["target_date"] == date_max + DAY).all()
    assert len(result.recovered) == len(daily)
    json.dumps(result.metadata)  # serialisable for the backend
    assert result.metadata["quantile_levels"] == GRID
    assert result.metadata["config"]["recovery"]["min_available_share"] == CONFIG.recovery.min_available_share
    assert {"python", "numpy", "pandas", "fresyn_ml"} <= set(result.metadata["libraries"])


def test_case_primary_method_available():
    daily, hourly = tables()
    stub = Stub()
    result = run_pipeline(daily, hourly, primary=stub, select=False)
    products = by_product(result)
    assert products.loc["FULL", "result_status"] == "available"
    assert products.loc["FULL", "method"] == "stub_quantile"
    assert result.metadata["methods"]["selection"] is None
    assert set(tomorrow(result, "FULL")["method"]) == {"stub_quantile"}
    assert len(tomorrow(result, "FULL")) == len(GRID)
    # Backtest model learns before the first backtest day; tomorrow's after the last data day.
    last = daily["date"].max()
    assert stub.calls == [(last - 7 * DAY, list(pd.date_range(last - 6 * DAY, last))), (last, [last + DAY])]


def test_selection_serves_moving_average_when_it_beats_the_primary():
    daily, hourly = tables()
    stub = Stub()  # constant 10..19 is far from the synthetic sales
    result = run_pipeline(daily, hourly, primary=stub)
    selection = result.metadata["methods"]["selection"]
    assert selection["chosen"] == "moving_average_7" and selection["pairs"] > 0
    assert selection["losses"]["moving_average_7"] < selection["losses"]["stub_quantile"]
    assert result.metadata["methods"]["primary"] == "moving_average_7"
    full = by_product(result).loc["FULL"]
    assert full["result_status"] == "available" and full["method"] == "moving_average_7"
    assert set(tomorrow(result, "FULL")["method"]) == {"moving_average_7"}
    assert len(stub.calls) == 1  # no model trained for tomorrow once it lost
    json.dumps(result.metadata, allow_nan=False)


def test_select_primary_scores_common_in_stock_days_and_keeps_first_on_tie():
    levels = [0.5]
    day = pd.Timestamp("2024-01-02")
    quantiles = pd.DataFrame([
        {"product_code": p, "kind": "backtest", "method": m, "target_date": day, "quantile_level": 0.5, "value": v}
        for p, m, v in [("A", "model", 4.0), ("A", "average", 5.0), ("B", "model", 9.0),
                        ("C", "model", 0.0), ("C", "average", 9.0)]
    ])
    outcomes = pd.DataFrame({"product_code": ["A", "B", "C"], "target_date": [day] * 3,
                             "actual": [5.0, 9.0, 9.0], "status": ["in_stock", "in_stock", "stockout"]})
    # Only A counts: B lacks the average, C is a stock-out day.
    chosen = select_primary(quantiles, outcomes, ["model", "average"], levels)
    assert chosen == {"metric": "pinball_in_stock_backtest", "pairs": 1,
                      "losses": {"model": 0.5, "average": 0.0}, "chosen": "average"}
    tie = quantiles.assign(value=5.0)
    assert select_primary(tie, outcomes, ["model", "average"], levels)["chosen"] == "model"
    none = select_primary(quantiles, outcomes.assign(status="stockout"), ["model", "average"], levels)
    assert none["pairs"] == 0 and none["losses"] is None and none["chosen"] == "model"


def test_case_fallback_has_method_grid_and_cause():
    daily, hourly = tables()
    result = run_pipeline(daily, hourly, primary=Stub(products=()))
    out = by_product(result).loc["OUT"]
    assert out["result_status"] == "fallback" and out["method"] == "fallback_baseline"
    assert "short_history" in out["warnings"]
    assert list(tomorrow(result, "OUT")["quantile_level"]) == GRID


def test_case_not_enough_data_is_unavailable():
    daily, hourly = tables()
    new = daily[daily["product_code"] == "FULL"].tail(5).assign(product_code="NEW")
    new_hours = hourly[(hourly["product_code"] == "FULL") & hourly["date"].isin(new["date"])].assign(product_code="NEW")
    ended = daily[(daily["product_code"] == "OUT")].iloc[:20].assign(product_code="ENDED")
    ended_hours = hourly[(hourly["product_code"] == "OUT") & hourly["date"].isin(ended["date"])].assign(product_code="ENDED")
    daily = pd.concat([daily, new, ended], ignore_index=True)
    hourly = pd.concat([hourly, new_hours, ended_hours], ignore_index=True)
    result = run_pipeline(daily, hourly)
    products = by_product(result)
    assert products.loc["NEW", "result_status"] == "unavailable"
    assert {"short_history", "insufficient_forecast_data"} <= set(products.loc["NEW", "warnings"])
    assert products.loc["ENDED", "result_status"] == "unavailable"  # history ended before date_max
    assert "insufficient_forecast_data" in products.loc["ENDED", "warnings"]
    assert pd.isna(products.loc["NEW", "method"])
    assert tomorrow(result, "NEW").empty and tomorrow(result, "ENDED").empty


def test_case_every_product_unavailable_is_still_a_valid_run():
    daily, hourly = tables(days=5)
    result = run_pipeline(daily, hourly)
    assert set(result.products["result_status"]) == {"unavailable"}
    assert result.quantiles[result.quantiles["kind"] == "tomorrow"].empty
    assert all(warnings for warnings in result.products["warnings"])


def test_daily_only_file_forecasts_from_observed_sales():
    daily, hourly = tables(with_hourly=False)
    result = run_pipeline(daily, hourly)
    assert set(result.products["result_status"]) == {"fallback"}
    assert all("missing_stockout_signal" in w for w in result.products["warnings"])


def test_case_backtest_origin_and_shared_grid():
    daily, hourly = tables()
    result = run_pipeline(daily, hourly, primary=Stub())
    backtest = result.quantiles[result.quantiles["kind"] == "backtest"]
    assert ((backtest["target_date"] - backtest["forecast_origin_date"]) == DAY).all()
    assert set(backtest["method"]) == {"fallback_baseline", "moving_average_7", "stub_quantile"}
    last = daily["date"].max()
    assert set(backtest["target_date"]) == set(pd.date_range(last - 6 * DAY, last))
    for _, group in backtest.groupby(["product_code", "method", "target_date"]):
        assert list(group["quantile_level"]) == GRID


@pytest.mark.parametrize("cut", ["2026-01-25", "2026-02-03"])
def test_case_backtest_ignores_data_from_t_on(cut):
    daily, hourly = tables()
    config = replace(CONFIG, backtest_days=60)  # every day is a backtest target in both runs

    def backtest(d, h):
        q = run_pipeline(d, h, config=config).quantiles
        return q[q["kind"] == "backtest"]

    assert check_cut_future(backtest, daily, hourly, pd.Timestamp(cut), date_column="target_date") > 0


def test_grid_with_more_than_two_decimals():
    levels = (0.125, 0.5, 0.875)
    config = replace(CONFIG, quantile_levels=levels, baseline=replace(CONFIG.baseline, quantile_levels=levels))
    result = run_pipeline(*tables(), config=config)
    assert sorted(set(result.quantiles["quantile_level"])) == list(levels)


def _swap_first_two_values(result):
    values = result.quantiles["value"].to_numpy(copy=True)
    values[0], values[1] = values[1] + 5.0, values[0]
    result.quantiles = result.quantiles.assign(value=values)


@pytest.mark.parametrize(
    "corrupt, message",
    [
        (lambda r: setattr(r, "products", r.products.iloc[1:]), "missing from output"),
        (lambda r: setattr(r, "quantiles", r.quantiles.drop(index=r.quantiles.index[0])), "levels differ"),
        (lambda r: _swap_first_two_values(r), "non-decreasing"),
        (lambda r: setattr(r, "products", r.products.assign(warnings=[["made_up"]] * len(r.products))), "catalogue"),
        (lambda r: setattr(r, "products", r.products.assign(result_status="unavailable", method=None)), "unavailable product has tomorrow"),
    ],
)
def test_case_wrong_output_is_rejected(corrupt, message):
    daily, hourly = tables()
    result = run_pipeline(daily, hourly)
    corrupt(result)
    with pytest.raises(PipelineOutputError, match=message):
        validate_output(result, daily, CONFIG)


@pytest.mark.parametrize("corruption", ["unknown_quantile_product", "null_quantile_method",
    "wrong_recovered_product", "wrong_recovered_date", "infinite_recovery", "infinite_observed"])
def test_output_boundary_rejects_foreign_keys_and_nonfinite_recovery(corruption):
    daily, hourly = tables()
    result = run_pipeline(daily, hourly, primary=None)
    if corruption == "unknown_quantile_product":
        extra = result.quantiles[result.quantiles["kind"] == "backtest"].copy()
        extra["product_code"] = "NOT_IN_INPUT"
        result.quantiles = pd.concat([result.quantiles, extra], ignore_index=True)
    elif corruption == "null_quantile_method":
        index = result.quantiles[result.quantiles["kind"] == "backtest"].index
        result.quantiles.loc[index, "method"] = None
    elif corruption == "wrong_recovered_product":
        result.recovered.loc[0, "product_code"] = "NOT_IN_INPUT"
    elif corruption == "wrong_recovered_date":
        result.recovered.loc[0, "date"] -= 100 * DAY
    elif corruption == "infinite_recovery":
        result.recovered.loc[0, "recovered_qty"] = float("inf")
    else:
        result.recovered.loc[0, "observed_qty"] = float("inf")
    with pytest.raises(PipelineOutputError):
        validate_output(result, daily, CONFIG)
