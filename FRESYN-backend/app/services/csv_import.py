"""Accept a validated CSV snapshot atomically; pipeline execution is separate."""

from dataclasses import dataclass
from datetime import date
from typing import BinaryIO

from sqlalchemy import insert, select, text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.exc import DBAPIError

from app.models import Dataset, DatasetProduct, PipelineRun, Product, SalesDaily, SalesHourly, Store
from app.services.csv_reader import read_csv
from app.services.csv_validation import ValidatedCsv, validate_and_adapt
from app.services.import_budget import ImportBudget, ImportTimedOut


class StoreNotFound(ValueError):
    pass


class RunInProgress(ValueError):
    pass


class ProductUnitConflict(ValueError):
    def __init__(self, details: list[dict[str, str]]):
        self.total_conflicts = len(details)
        self.details = details[:100]
        super().__init__(f"Product units conflict: {self.total_conflicts}")


@dataclass(frozen=True)
class ImportResult:
    dataset_id: int
    run_id: int
    rows: int
    products: int
    date_min: date
    date_max: date
    status: str = "queued"


def _execute(connection: Connection, statement, parameters=None):
    budget = connection.get_execution_options().get("csv_import_budget")
    try:
        if budget is not None:
            milliseconds = max(1, int(budget.remaining() * 1000))
            connection.execute(text("SELECT set_config('statement_timeout', :timeout, true)"),
                               {"timeout": f"{milliseconds}ms"})
        result = connection.execute(statement) if parameters is None else connection.execute(statement, parameters)
    except DBAPIError as error:
        if budget is not None and getattr(error.orig, "sqlstate", None) == "57014":
            raise ImportTimedOut("Database statement exceeded import budget") from error
        raise
    if budget is not None:
        budget.remaining()
    return result


def _insert_batches(connection: Connection, model, rows):
    # Bound parameter count and temporary dict allocations for hourly tables.
    batch = []
    for row in rows:
        batch.append(row)
        if len(batch) == 1000:
            _execute(connection, insert(model), batch)
            batch = []
    if batch:
        _execute(connection, insert(model), batch)


def _check_units(connection: Connection, store_id: int, incoming: dict[str, dict]):
    published = _execute(connection,
        select(Product.external_code, DatasetProduct.unit, Dataset.is_active)
        .join(DatasetProduct, DatasetProduct.product_id == Product.id)
        .join(Dataset, Dataset.id == DatasetProduct.dataset_id)
        .where(Product.store_id == store_id, Dataset.active_run_id.is_not(None))
        .order_by(Dataset.is_active.desc(), Dataset.id.desc())
    )
    active_codes = set()
    conflicts = {}
    for code, unit, active in published:
        if code not in incoming or code in active_codes:
            continue
        if active:
            active_codes.add(code)
        if unit.strip() != incoming[code]["unit"]:
            conflicts.setdefault(code, {
                "product_code": code, "existing_unit": unit.strip(),
                "incoming_unit": incoming[code]["unit"],
            })
    if conflicts:
        raise ProductUnitConflict([conflicts[code] for code in sorted(conflicts)])


def _write_snapshot(connection: Connection, data: ValidatedCsv, store_id: int, file_name: str) -> ImportResult:
    incoming = {}
    for row in data.daily.itertuples(index=False):
        product = incoming.setdefault(row.product_code, {"unit": row.quantity_unit, "name": None, "name_date": None})
        if row.product_name is not None and (product["name_date"] is None or row.date > product["name_date"]):
            product.update(name=row.product_name, name_date=row.date)
    _check_units(connection, store_id, incoming)

    product_ids = dict(_execute(connection,
        select(Product.external_code, Product.id).where(Product.store_id == store_id)
    ).all())
    # Return IDs by external_code rather than assuming RETURNING row order.
    missing = sorted(incoming.keys() - product_ids.keys())
    for start in range(0, len(missing), 1000):
        created = _execute(connection,
            insert(Product).returning(Product.external_code, Product.id),
            [{"store_id": store_id, "external_code": code} for code in missing[start:start + 1000]],
        )
        product_ids.update(created.all())

    first, last = min(data.daily["date"]), max(data.daily["date"])
    dataset_id = _execute(connection, insert(Dataset).values(
        store_id=store_id, file_name=file_name, file_sha256=data.file_sha256,
        row_count=len(data.daily), date_min=first, date_max=last,
        is_active=False, active_run_id=None,
    ).returning(Dataset.id)).scalar_one()
    _insert_batches(connection, DatasetProduct, (
        {"dataset_id": dataset_id, "product_id": product_ids[code], "store_id": store_id,
         "name": product["name"], "unit": product["unit"]}
        for code, product in incoming.items()
    ))
    _insert_batches(connection, SalesDaily, (
        {"dataset_id": dataset_id, "product_id": product_ids[row.product_code],
         "sales_date": row.date, "sale_qty": row.sale_qty, "stockout_hours": None}
        for row in data.daily.itertuples(index=False)
    ))
    _insert_batches(connection, SalesHourly, (
        {"dataset_id": dataset_id, "product_id": product_ids[row.product_code],
         "sales_date": row.date, "hour": row.hour, "sale_qty": row.sale_qty, "is_stockout": row.is_stockout}
        for row in data.hourly.itertuples(index=False)
    ))
    run_id = _execute(connection, insert(PipelineRun).values(
        dataset_id=dataset_id, status="queued",
    ).returning(PipelineRun.id)).scalar_one()
    return ImportResult(dataset_id, run_id, len(data.daily), len(incoming), first, last)


def import_csv(engine: Engine, stream: BinaryIO, *, store_id: int, file_name: str,
               budget: ImportBudget | None = None, check_owner=None) -> ImportResult:
    """Read/validate before locking; return only after the snapshot commits.

    Uses its own READ COMMITTED transaction. The store must already exist.
    Original file retention, HTTP mapping and background execution are separate.
    """
    budget = budget or ImportBudget.start(120)
    budget.remaining()
    data = validate_and_adapt(read_csv(stream))
    budget.remaining()
    with engine.connect().execution_options(isolation_level="READ COMMITTED", csv_import_budget=budget) as connection:
        with connection.begin():
            store = _execute(connection, select(Store.id).where(Store.id == store_id).with_for_update()).scalar_one_or_none()
            if store is None:
                raise StoreNotFound("Store does not exist")
            if check_owner is not None:
                check_owner()
            # A new statement after the lock sees a competing upload's commit.
            running = _execute(connection,
                select(PipelineRun.id).join(Dataset, Dataset.id == PipelineRun.dataset_id)
                .where(Dataset.store_id == store_id, PipelineRun.status.in_(("queued", "running")))
                .limit(1)
            ).scalar_one_or_none()
            if running is not None:
                raise RunInProgress("Store already has a queued or running pipeline")
            result = _write_snapshot(connection, data, store_id, file_name)
            budget.remaining()
            if check_owner is not None:
                check_owner()
    return result
