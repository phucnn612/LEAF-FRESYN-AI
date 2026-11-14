from collections import defaultdict
from datetime import timedelta

from sqlalchemy import select

from fresyn_ml.decision import recommend

from app.models import CostSetting, Dataset, DatasetProduct, ForecastQuantile, Product, RunProduct
from app.services.datasets import active_context
from app.services.errors import ServiceError
from app.services.products import _product

ASSUMPTIONS = {"carryover_stock": "not_applied", "pack_rounding": "not_applied", "delivery": "before_opening"}


def _decide(result_status, warnings, pairs, method, c_d, c_t, target):
    """C on the served quantiles of one product; shared by the per-product and store-wide endpoints."""
    if (result_status == "unavailable") == bool(pairs):
        raise ServiceError("internal_error", "Phân vị đang phục vụ không hợp lệ.")
    choice = recommend(pairs, c_d, c_t, target_date=target) if pairs and c_d is not None else None
    return {"costs": None if c_d is None else {"c_d": c_d, "c_t": c_t},
            "alpha": None if choice is None else choice.alpha,
            "recommended_qty": None if choice is None else choice.recommended_qty,
            "method": method if pairs else None, "result_status": result_status,
            "warnings": sorted(set(warnings) | set(choice.warnings if choice else ()))}


def recommendation(engine, store_id, product_id, *, c_d=None, c_t=None):
    if (c_d is None) != (c_t is None):
        raise ServiceError("cost_invalid", "Cần truyền đồng thời hai chi phí.")
    with engine.connect() as connection:
        active, unit = _product(connection, store_id, product_id)
        dataset_id, run_id = active["dataset_id"], active["run_id"]
        product = connection.execute(select(RunProduct.result_status, RunProduct.warnings).where(
            RunProduct.run_id == run_id, RunProduct.dataset_id == dataset_id,
            RunProduct.product_id == product_id)).one_or_none()
        if product is None:
            raise ServiceError("internal_error", "Kết quả sản phẩm chưa đầy đủ.")
        origin = connection.execute(select(Dataset.date_max).where(Dataset.id == dataset_id)).scalar_one()
        rows = connection.execute(select(ForecastQuantile.__table__).where(
            ForecastQuantile.run_id == run_id, ForecastQuantile.dataset_id == dataset_id,
            ForecastQuantile.product_id == product_id, ForecastQuantile.kind == "tomorrow")
            .order_by(ForecastQuantile.quantile_level)).mappings().all()
        if c_d is None:
            saved = connection.execute(select(CostSetting.cost_over, CostSetting.cost_under)
                .where(CostSetting.product_id == product_id)).one_or_none()
            if saved:
                c_d, c_t = map(float, saved)
    target = origin + timedelta(days=1)
    pairs = [(float(row["quantile_level"]), float(row["value"])) for row in rows]
    decided = _decide(product.result_status, product.warnings, pairs,
                      rows[0]["method"] if rows else None, c_d, c_t, target)
    return {"dataset_id": dataset_id, "run_id": run_id, "product_id": product_id, "unit": unit,
            "target_date": target, **decided,
            "quantiles": [{"level": level, "value": value} for level, value in pairs],
            "assumptions": ASSUMPTIONS}


def store_recommendations(engine, store_id):
    """Every product of the served dataset/run with its saved costs, read in one snapshot."""
    with engine.connect() as connection:
        active = active_context(connection, store_id)
        dataset_id, run_id = active["dataset_id"], active["run_id"]
        origin = connection.execute(select(Dataset.date_max).where(Dataset.id == dataset_id)).scalar_one()
        products = connection.execute(select(
            Product.id.label("product_id"), Product.external_code.label("product_code"), DatasetProduct.name,
            DatasetProduct.unit, RunProduct.result_status, RunProduct.warnings,
        ).join(DatasetProduct, (DatasetProduct.product_id == Product.id) & (DatasetProduct.dataset_id == dataset_id))
          .outerjoin(RunProduct, (RunProduct.product_id == Product.id) & (RunProduct.run_id == run_id)
                     & (RunProduct.dataset_id == dataset_id))
          .where(Product.store_id == store_id).order_by(Product.external_code)).mappings().all()
        if any(row["result_status"] is None for row in products):
            raise ServiceError("internal_error", "Kết quả sản phẩm đã công bố không đầy đủ.")
        quantiles = connection.execute(select(
            ForecastQuantile.product_id, ForecastQuantile.quantile_level, ForecastQuantile.value, ForecastQuantile.method,
        ).where(ForecastQuantile.run_id == run_id, ForecastQuantile.dataset_id == dataset_id,
                ForecastQuantile.kind == "tomorrow")
          .order_by(ForecastQuantile.product_id, ForecastQuantile.quantile_level)).all()
        costs = dict((row.product_id, (float(row.cost_over), float(row.cost_under))) for row in connection.execute(
            select(CostSetting.product_id, CostSetting.cost_over, CostSetting.cost_under).where(
                CostSetting.product_id.in_(select(DatasetProduct.product_id).where(DatasetProduct.dataset_id == dataset_id)))))
    target = origin + timedelta(days=1)
    pairs, methods = defaultdict(list), {}
    for row in quantiles:
        pairs[row.product_id].append((float(row.quantile_level), float(row.value)))
        methods.setdefault(row.product_id, row.method)  # like the per-product endpoint: first row by level
    items = []
    for product in products:
        product_id = product["product_id"]
        c_d, c_t = costs.get(product_id, (None, None))
        items.append({"product_id": product_id, "product_code": product["product_code"], "name": product["name"],
                      "unit": product["unit"],
                      **_decide(product["result_status"], product["warnings"], pairs.get(product_id, []),
                                methods.get(product_id), c_d, c_t, target)})
    return {"dataset_id": dataset_id, "run_id": run_id, "target_date": target, "assumptions": ASSUMPTIONS,
            "items": items}
