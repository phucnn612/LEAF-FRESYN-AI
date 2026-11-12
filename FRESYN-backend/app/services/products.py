from decimal import Decimal, ROUND_HALF_UP, localcontext

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import Connection, Engine

from app.models import CostSetting, DatasetProduct, PipelineRun, Product, RecoveredDemand, RunProduct, SalesDaily, SalesHourly, Store
from app.services.datasets import active_context
from app.services.errors import ServiceError


def _product(connection: Connection, store_id: int, product_id: int):
    exists = connection.execute(select(Product.id).where(Product.id == product_id, Product.store_id == store_id)).scalar_one_or_none()
    if exists is None:
        raise ServiceError("not_found", "Không tìm thấy mặt hàng.")
    active = active_context(connection, store_id)
    unit = connection.execute(select(DatasetProduct.unit).where(
        DatasetProduct.dataset_id == active["dataset_id"], DatasetProduct.product_id == product_id,
    )).scalar_one_or_none()
    if unit is None:
        raise ServiceError("not_found", "Mặt hàng không thuộc bộ dữ liệu đang phục vụ.")
    return active, unit


def product_list(engine: Engine, store_id: int):
    with engine.connect() as connection:
        active = active_context(connection, store_id)
        history = select(SalesDaily.product_id, func.count().label("observed_days"),
                         func.min(SalesDaily.sales_date).label("date_min"), func.max(SalesDaily.sales_date).label("date_max"))
        history = history.where(SalesDaily.dataset_id == active["dataset_id"]).group_by(SalesDaily.product_id).subquery()
        rows = connection.execute(select(
            Product.id.label("product_id"), Product.external_code.label("product_code"), DatasetProduct.name,
            DatasetProduct.unit, history.c.observed_days, history.c.date_min, history.c.date_max,
            RunProduct.result_status, RunProduct.warnings,
        ).join(DatasetProduct, DatasetProduct.product_id == Product.id)
          .join(history, history.c.product_id == Product.id)
          .outerjoin(RunProduct, (RunProduct.product_id == Product.id) & (RunProduct.run_id == active["run_id"])
                     & (RunProduct.dataset_id == active["dataset_id"]))
          .where(DatasetProduct.dataset_id == active["dataset_id"], Product.store_id == store_id)
          .order_by(Product.external_code)).mappings().all()
        if any(row["result_status"] is None for row in rows):
            raise ServiceError("internal_error", "Kết quả sản phẩm đã công bố không đầy đủ.")
        return {"dataset_id": active["dataset_id"], "run_id": active["run_id"], "products": rows}


def product_demand(engine: Engine, store_id: int, product_id: int):
    with engine.connect() as connection:
        active, unit = _product(connection, store_id, product_id)
        metadata = connection.execute(select(PipelineRun.run_metadata).where(
            PipelineRun.id == active["run_id"], PipelineRun.dataset_id == active["dataset_id"])).scalar_one()
        hours = ((metadata or {}).get("config") or {}).get("selling_hours")
        totals = {}
        if (isinstance(hours, (list, tuple)) and len(hours) == 2
                and all(type(hour) is int for hour in hours) and 0 <= hours[0] <= hours[1] <= 23):
            # Derive from the frozen run's window; do not mutate shared snapshot rows.
            known = func.count(SalesHourly.is_stockout)
            stockout = func.count().filter(SalesHourly.is_stockout.is_(True))
            counts = connection.execute(select(SalesHourly.sales_date, stockout).where(
                SalesHourly.dataset_id == active["dataset_id"], SalesHourly.product_id == product_id,
                SalesHourly.hour.between(*hours)).group_by(SalesHourly.sales_date)
                .having(known == hours[1] - hours[0] + 1))
            totals = dict(counts.all())
        rows = connection.execute(select(
            SalesDaily.sales_date.label("date"), SalesDaily.sale_qty.label("observed_qty"),
            RecoveredDemand.recovered_qty, RecoveredDemand.is_censored, RecoveredDemand.method,
        ).outerjoin(RecoveredDemand, (RecoveredDemand.dataset_id == SalesDaily.dataset_id)
            & (RecoveredDemand.product_id == SalesDaily.product_id) & (RecoveredDemand.sales_date == SalesDaily.sales_date)
            & (RecoveredDemand.run_id == active["run_id"]))
          .where(SalesDaily.dataset_id == active["dataset_id"], SalesDaily.product_id == product_id)
          .order_by(SalesDaily.sales_date)).mappings().all()
        return {"dataset_id": active["dataset_id"], "run_id": active["run_id"],
                "product_id": product_id, "unit": unit,
                "days": [{**row, "stockout_hours": totals.get(row["date"])} for row in rows]}


def _counts(total, known, stockout):
    return {"known_count": known, "stockout_count": stockout, "unknown_count": total - known,
            "stockout_rate": stockout / known if known else None}


def product_stockouts(engine: Engine, store_id: int, product_id: int):
    with engine.connect() as connection:
        active, _ = _product(connection, store_id, product_id)
        timezone = connection.execute(select(Store.timezone).where(Store.id == store_id)).scalar_one()
        days = connection.execute(select(
            func.extract("isodow", SalesDaily.sales_date), func.count(),
        ).where(SalesDaily.dataset_id == active["dataset_id"], SalesDaily.product_id == product_id)
          .group_by(func.extract("isodow", SalesDaily.sales_date))).all()
        day_counts = {int(weekday) - 1: count for weekday, count in days}
        known = func.count().filter(SalesHourly.is_stockout.is_not(None))
        stockout = func.count().filter(SalesHourly.is_stockout.is_(True))
        hourly_query = select(SalesHourly.hour, known, stockout).where(
            SalesHourly.dataset_id == active["dataset_id"], SalesHourly.product_id == product_id,
        ).group_by(SalesHourly.hour)
        by_hour = {hour: (count, out) for hour, count, out in connection.execute(hourly_query)}
        weekday = func.extract("isodow", SalesHourly.sales_date)
        by_weekday = {int(day) - 1: (count, out) for day, count, out in connection.execute(
            select(weekday, known, stockout).where(SalesHourly.dataset_id == active["dataset_id"],
                SalesHourly.product_id == product_id).group_by(weekday))}
        return {"dataset_id": active["dataset_id"], "run_id": active["run_id"], "product_id": product_id,
                "timezone": timezone,
                "by_hour": [{"hour": hour, **_counts(sum(day_counts.values()), *by_hour.get(hour, (0, 0)))}
                            for hour in range(24)],
                "by_weekday": [{"weekday": day, **_counts(day_counts.get(day, 0) * 24, *by_weekday.get(day, (0, 0)))}
                               for day in range(7)]}


def _costs(connection: Connection, product_id: int, unit: str):
    saved = connection.execute(select(CostSetting.cost_over, CostSetting.cost_under, CostSetting.updated_at)
        .where(CostSetting.product_id == product_id)).one_or_none()
    return {"product_id": product_id, "unit": unit,
            "costs": None if saved is None else {"c_d": saved.cost_over, "c_t": saved.cost_under},
            "updated_at": None if saved is None else saved.updated_at}


def product_costs(engine: Engine, store_id: int, product_id: int):
    with engine.connect() as connection:
        _, unit = _product(connection, store_id, product_id)
        return _costs(connection, product_id, unit)


def save_costs(engine: Engine, store_id: int, product_id: int, *, c_d: Decimal, c_t: Decimal):
    values = []
    with localcontext() as context:
        context.prec = 28
        for value in (c_d, c_t):
            if not value.is_finite() or not 0 < value < Decimal("10000000000000000"):
                raise ServiceError("cost_invalid", "Chi phí phải dương, hữu hạn và vừa kiểu lưu trữ.")
            rounded = value.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
            if not 0 < rounded < Decimal("10000000000000000"):
                raise ServiceError("cost_invalid", "Chi phí sau làm tròn không vừa kiểu lưu trữ.")
            values.append(rounded)
    with engine.begin() as connection:
        # Match the publication lock order before using the active unit for a write.
        connection.execute(select(Store.id).where(Store.id == store_id).with_for_update())
        _, unit = _product(connection, store_id, product_id)
        statement = insert(CostSetting).values(product_id=product_id, cost_over=values[0], cost_under=values[1])
        connection.execute(statement.on_conflict_do_update(index_elements=[CostSetting.product_id],
            set_={"cost_over": values[0], "cost_under": values[1], "updated_at": func.now()}))
        return _costs(connection, product_id, unit)
