from datetime import timedelta

from sqlalchemy import select

from fresyn_ml.decision import recommend

from app.models import CostSetting, Dataset, ForecastQuantile, RunProduct
from app.services.errors import ServiceError
from app.services.products import _product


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
    if ((product.result_status == "unavailable" and rows)
            or (product.result_status != "unavailable" and not rows)):
        raise ServiceError("internal_error", "Phân vị đang phục vụ không hợp lệ.")
    pairs = [(float(row["quantile_level"]), float(row["value"])) for row in rows]
    choice = recommend(pairs, c_d, c_t, target_date=target) if pairs and c_d is not None else None
    return {"dataset_id": dataset_id, "run_id": run_id, "product_id": product_id, "unit": unit,
            "target_date": target, "costs": None if c_d is None else {"c_d": c_d, "c_t": c_t},
            "alpha": None if choice is None else choice.alpha,
            "recommended_qty": None if choice is None else choice.recommended_qty,
            "quantiles": [{"level": level, "value": value} for level, value in pairs],
            "method": rows[0]["method"] if rows else None, "result_status": product.result_status,
            "warnings": sorted(set(product.warnings) | set(choice.warnings if choice else ())),
            "assumptions": {"carryover_stock": "not_applied", "pack_rounding": "not_applied", "delivery": "before_opening"}}
