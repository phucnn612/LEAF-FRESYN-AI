"""Exercise the migrated PostgreSQL schema, not a SQLite approximation."""

from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    CostSetting, Dataset, DatasetProduct, ForecastQuantile, PipelineRun, Product,
    RecoveredDemand, RunProduct, SalesDaily, SalesHourly,
)


def rejected(db, statement, constraint):
    # Recover from the expected SQL failure without aborting the enclosing test.
    with pytest.raises(IntegrityError) as error:
        with db.begin_nested():
            db.execute(statement)
    assert error.value.orig.diag.constraint_name == constraint


def forecast(graph, **changes):
    return {
        "run_id": graph.run, "dataset_id": graph.dataset, "product_id": graph.product,
        "target_date": graph.day + timedelta(days=1), "forecast_origin_date": graph.day,
        "kind": "tomorrow", "method": "lightgbm_quantile",
        "quantile_level": Decimal("0.5"), "value": Decimal("3.5"), **changes,
    }


def test_orm_round_trip_preserves_identity_nulls_flags_and_json(db, graph):
    for hour, flag in enumerate((None, False, True)):
        db.execute(insert(SalesHourly).values(
            dataset_id=graph.dataset, product_id=graph.product, sales_date=graph.day,
            hour=hour, sale_qty=None, is_stockout=flag,
        ))
    db.execute(update(PipelineRun).where(PipelineRun.id == graph.run).values(
        run_metadata={"metadata_version": 1, "quantile_levels": [0.5]},
    ))
    db.execute(insert(RecoveredDemand).values(
        run_id=graph.run, dataset_id=graph.dataset, product_id=graph.product,
        sales_date=graph.day, recovered_qty=None, is_censored=None, method="missing_signal",
    ))
    with Session(bind=db, join_transaction_mode="create_savepoint") as session:
        product = session.get(Product, graph.product)
        assert product.external_code == "001"
        assert session.get(Product, graph.other_product).external_code == "001"
        assert session.get(DatasetProduct, (graph.dataset, graph.product)).name is None
        assert session.get(SalesDaily, (graph.dataset, graph.product, graph.day)).stockout_hours is None
        hours = session.scalars(select(SalesHourly).order_by(SalesHourly.hour)).all()
        assert [row.is_stockout for row in hours] == [None, False, True]
        assert all(row.sale_qty is None for row in hours)
        recovered = session.get(RecoveredDemand, (graph.run, graph.product, graph.day))
        assert recovered.recovered_qty is None and recovered.is_censored is None
        assert session.get(RunProduct, (graph.run, graph.product)).warnings == []
        run = session.get(PipelineRun, graph.run)
        assert run.run_metadata == {"metadata_version": 1, "quantile_levels": [0.5]}
        assert run.created_at.tzinfo is not None


def test_daily_only_snapshot_is_valid(db, graph):
    assert db.scalar(select(func.count()).select_from(SalesDaily)) == 1
    assert db.scalar(select(func.count()).select_from(SalesHourly)) == 0
    assert db.scalar(select(Dataset.is_active).where(Dataset.id == graph.dataset)) is False
    assert db.scalar(select(Dataset.active_run_id).where(Dataset.id == graph.dataset)) is None


def test_numeric_rounding_matches_24_hour_contract_example(db, graph):
    db.execute(insert(SalesHourly), [
        {"dataset_id": graph.dataset, "product_id": graph.product, "sales_date": graph.day,
         "hour": hour, "sale_qty": Decimal("0.1000005")}
        for hour in range(24)
    ])
    daily = db.scalar(select(SalesDaily.sale_qty))
    total = db.scalar(select(func.sum(SalesHourly.sale_qty)))
    assert daily == Decimal("2.400012")
    assert total == Decimal("2.400024")
    assert abs(total - daily) == Decimal("0.000012")
    assert abs(total - daily) <= Decimal("0.0000135")


def test_cost_and_forecast_round_trip_as_decimals(db, graph):
    db.execute(insert(CostSetting).values(
        product_id=graph.product, cost_over=Decimal("1.23445"), cost_under=Decimal("0.0001"),
    ))
    db.execute(insert(ForecastQuantile).values(**forecast(graph)))
    assert db.execute(select(CostSetting.cost_over, CostSetting.cost_under)).one() == (
        Decimal("1.2345"), Decimal("0.0001"),
    )
    assert db.execute(select(ForecastQuantile.quantile_level, ForecastQuantile.value)).one() == (
        Decimal("0.500000"), Decimal("3.500000"),
    )


def test_product_code_cannot_repeat_within_store(db, graph):
    rejected(db, insert(Product).values(store_id=graph.store, external_code="001"),
             "uq_product_store_id_external_code")


def test_daily_composite_primary_key_rejects_duplicates(db, graph):
    rejected(db, insert(SalesDaily).values(
        dataset_id=graph.dataset, product_id=graph.product, sales_date=graph.day, sale_qty=0,
    ), "pk_sales_daily")


def test_snapshot_product_cannot_link_another_stores_product(db, graph):
    rejected(db, insert(DatasetProduct).values(
        dataset_id=graph.dataset, product_id=graph.other_product, store_id=graph.store, unit="kg",
    ), "fk_dataset_product_product_id_product")


def test_snapshot_product_cannot_link_another_stores_dataset(db, graph):
    rejected(db, insert(DatasetProduct).values(
        dataset_id=graph.other_dataset, product_id=graph.product, store_id=graph.store, unit="kg",
    ), "fk_dataset_product_dataset_id_dataset")


def test_run_product_must_belong_to_runs_dataset(db, graph):
    rejected(db, update(RunProduct).where(RunProduct.run_id == graph.run).values(
        dataset_id=graph.second_dataset,
    ), "fk_run_product_run_id_pipeline_run")


def test_run_product_requires_product_in_snapshot(db, graph):
    rejected(db, insert(RunProduct).values(
        run_id=graph.run, dataset_id=graph.dataset, product_id=graph.other_product,
        result_status="unavailable",
    ), "fk_run_product_dataset_id_dataset_product")


def test_forecast_cannot_claim_a_different_dataset(db, graph):
    rejected(db, insert(ForecastQuantile).values(**forecast(
        graph, dataset_id=graph.second_dataset,
    )), "fk_forecast_quantile_run_id_run_product")


def test_recovery_cannot_claim_a_different_dataset(db, graph):
    # A daily row in the second snapshot makes only the run linkage invalid.
    db.execute(insert(SalesDaily).values(
        dataset_id=graph.second_dataset, product_id=graph.product, sales_date=graph.day, sale_qty=1,
    ))
    rejected(db, insert(RecoveredDemand).values(
        run_id=graph.run, dataset_id=graph.second_dataset, product_id=graph.product,
        sales_date=graph.day, method="test", recovered_qty=1,
    ), "fk_recovered_demand_run_id_run_product")


@pytest.mark.parametrize("model, constraint, extra", [
    (SalesHourly, "fk_sales_hourly_dataset_id_sales_daily", {"hour": 0}),
    (RecoveredDemand, "fk_recovered_demand_dataset_id_sales_daily", {"method": "test"}),
])
def test_hourly_and_recovery_require_an_observed_day(db, graph, model, constraint, extra):
    values = {"dataset_id": graph.dataset, "product_id": graph.product,
              "sales_date": graph.day + timedelta(days=1), **extra}
    if model is RecoveredDemand:
        values["run_id"] = graph.run
    rejected(db, insert(model).values(**values), constraint)


def test_active_snapshot_requires_a_run_from_same_dataset(db, graph):
    rejected(db, update(Dataset).where(Dataset.id == graph.dataset).values(
        is_active=True,
    ), "ck_dataset_active_run_required")
    rejected(db, update(Dataset).where(Dataset.id == graph.dataset).values(
        active_run_id=graph.second_run,
    ), "fk_dataset_active_run")


def test_only_one_active_snapshot_and_switch_order(db, graph):
    db.execute(update(Dataset).where(Dataset.id == graph.dataset).values(
        active_run_id=graph.run, is_active=True,
    ))
    rejected(db, update(Dataset).where(Dataset.id == graph.second_dataset).values(
        active_run_id=graph.second_run, is_active=True,
    ), "uq_dataset_active_store")
    assert db.scalar(select(Dataset.id).where(Dataset.is_active)) == graph.dataset
    db.execute(update(Dataset).where(Dataset.id == graph.dataset).values(is_active=False))
    db.execute(update(Dataset).where(Dataset.id == graph.second_dataset).values(
        active_run_id=graph.second_run, is_active=True,
    ))
    assert db.execute(select(Dataset.id, Dataset.active_run_id).where(Dataset.is_active)).one() == (
        graph.second_dataset, graph.second_run,
    )
    assert db.scalar(select(Dataset.active_run_id).where(Dataset.id == graph.dataset)) == graph.run


@pytest.mark.parametrize("changes, constraint", [
    ({"row_count": 0}, "ck_dataset_row_count_positive"),
    ({"row_count": -1}, "ck_dataset_row_count_positive"),
    ({"date_min": "2026-12-01"}, "ck_dataset_date_range"),
])
def test_invalid_snapshot_values_are_rejected(db, graph, changes, constraint):
    rejected(db, update(Dataset).where(Dataset.id == graph.dataset).values(**changes), constraint)


@pytest.mark.parametrize("quantity", [Decimal("-1"), Decimal("NaN")])
def test_invalid_daily_quantities_are_rejected(db, graph, quantity):
    rejected(db, update(SalesDaily).values(sale_qty=quantity), "ck_sales_daily_sale_qty_nonnegative")


@pytest.mark.parametrize("hours", [-1, 25])
def test_invalid_stockout_hour_count_is_rejected(db, graph, hours):
    rejected(db, update(SalesDaily).values(stockout_hours=hours), "ck_sales_daily_stockout_hours_range")


@pytest.mark.parametrize("hour, quantity, constraint", [
    (-1, None, "ck_sales_hourly_hour_range"),
    (24, None, "ck_sales_hourly_hour_range"),
    (0, Decimal("-1"), "ck_sales_hourly_sale_qty_nonnegative"),
    (0, Decimal("NaN"), "ck_sales_hourly_sale_qty_nonnegative"),
])
def test_invalid_hourly_values_are_rejected(db, graph, hour, quantity, constraint):
    rejected(db, insert(SalesHourly).values(
        dataset_id=graph.dataset, product_id=graph.product, sales_date=graph.day,
        hour=hour, sale_qty=quantity,
    ), constraint)


@pytest.mark.parametrize("field", ["cost_over", "cost_under"])
@pytest.mark.parametrize("value", [Decimal("0"), Decimal("-1"), Decimal("NaN")])
def test_costs_must_be_positive_and_finite(db, graph, field, value):
    values = {"product_id": graph.product, "cost_over": Decimal("1"), "cost_under": Decimal("1"), field: value}
    rejected(db, insert(CostSetting).values(**values), f"ck_cost_setting_{field}_positive")


@pytest.mark.parametrize("changes, constraint", [
    ({"kind": "unknown"}, "ck_forecast_quantile_kind_values"),
    ({"quantile_level": Decimal("0")}, "ck_forecast_quantile_quantile_level_range"),
    ({"quantile_level": Decimal("1")}, "ck_forecast_quantile_quantile_level_range"),
    ({"quantile_level": Decimal("NaN")}, "ck_forecast_quantile_quantile_level_range"),
    ({"value": Decimal("-1")}, "ck_forecast_quantile_value_nonnegative"),
    ({"value": Decimal("NaN")}, "ck_forecast_quantile_value_nonnegative"),
])
def test_invalid_forecasts_are_rejected(db, graph, changes, constraint):
    rejected(db, insert(ForecastQuantile).values(**forecast(graph, **changes)), constraint)


def test_forecast_origin_must_precede_target(db, graph):
    rejected(db, insert(ForecastQuantile).values(**forecast(
        graph, forecast_origin_date=graph.day + timedelta(days=1),
    )), "ck_forecast_quantile_origin_before_target")


@pytest.mark.parametrize("quantity", [Decimal("-1"), Decimal("NaN")])
def test_invalid_recovered_quantities_are_rejected(db, graph, quantity):
    rejected(db, insert(RecoveredDemand).values(
        run_id=graph.run, dataset_id=graph.dataset, product_id=graph.product,
        sales_date=graph.day, recovered_qty=quantity, method="test",
    ), "ck_recovered_demand_recovered_qty_nonnegative")


def test_unknown_run_and_product_statuses_are_rejected(db, graph):
    rejected(db, update(PipelineRun).where(PipelineRun.id == graph.run).values(
        status="unknown",
    ), "ck_pipeline_run_status_values")
    rejected(db, update(RunProduct).where(RunProduct.run_id == graph.run).values(
        result_status="unknown",
    ), "ck_run_product_result_status_values")


@pytest.mark.parametrize("quantity", [Decimal("100000000000000"), Decimal("Infinity")])
def test_quantity_overflow_is_rejected(db, graph, quantity):
    with pytest.raises(DataError) as error:
        with db.begin_nested():
            db.execute(update(SalesDaily).values(sale_qty=quantity))
    assert error.value.orig.sqlstate == "22003"


def test_required_daily_quantity_cannot_be_null(db, graph):
    with pytest.raises(IntegrityError) as error:
        with db.begin_nested():
            db.execute(update(SalesDaily).values(sale_qty=None))
    assert error.value.orig.sqlstate == "23502"


def test_deleting_parent_does_not_cascade_history(db, graph):
    with pytest.raises(IntegrityError) as error:
        with db.begin_nested():
            db.execute(delete(Dataset).where(Dataset.id == graph.dataset))
    assert error.value.orig.sqlstate == "23503"
    assert db.scalar(select(func.count()).select_from(SalesDaily)) == 1
