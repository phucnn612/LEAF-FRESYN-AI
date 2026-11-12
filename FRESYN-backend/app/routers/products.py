from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.engine import Engine

from app.dependencies import get_engine, get_store_id
from app.schemas.products import CostInput, ProductCosts, ProductDemand, ProductList, ProductRecommendation, ProductStockouts
from app.services.products import product_costs, product_demand, product_list, product_stockouts, save_costs
from app.services.recommendations import recommendation

router = APIRouter(prefix="/api/v1/products", tags=["products"])
ApiEngine = Annotated[Engine, Depends(get_engine)]
StoreId = Annotated[int, Depends(get_store_id)]
ProductId = Annotated[int, Path(gt=0, le=9223372036854775807)]
PreviewCost = Annotated[float | None, Query(gt=0, allow_inf_nan=False)]


@router.get("", response_model=ProductList)
def products(engine: ApiEngine, store_id: StoreId):
    return product_list(engine, store_id)


@router.get("/{product_id}/demand", response_model=ProductDemand)
def demand(product_id: ProductId, engine: ApiEngine, store_id: StoreId):
    return product_demand(engine, store_id, product_id)


@router.get("/{product_id}/stockouts", response_model=ProductStockouts)
def stockouts(product_id: ProductId, engine: ApiEngine, store_id: StoreId):
    return product_stockouts(engine, store_id, product_id)


@router.get("/{product_id}/costs", response_model=ProductCosts)
def costs(product_id: ProductId, engine: ApiEngine, store_id: StoreId):
    return product_costs(engine, store_id, product_id)


@router.put("/{product_id}/costs", response_model=ProductCosts)
def put_costs(product_id: ProductId, body: CostInput, engine: ApiEngine, store_id: StoreId):
    return save_costs(engine, store_id, product_id, c_d=body.c_d, c_t=body.c_t)


@router.get("/{product_id}/recommendation", response_model=ProductRecommendation)
def get_recommendation(product_id: ProductId, engine: ApiEngine, store_id: StoreId,
                       c_d: PreviewCost = None, c_t: PreviewCost = None):
    return recommendation(engine, store_id, product_id, c_d=c_d, c_t=c_t)
