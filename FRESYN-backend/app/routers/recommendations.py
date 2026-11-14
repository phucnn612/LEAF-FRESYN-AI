from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.engine import Engine

from app.dependencies import get_engine, get_store_id
from app.schemas.products import StoreRecommendations
from app.services.recommendations import store_recommendations

router = APIRouter(prefix="/api/v1/recommendations", tags=["products"])
ApiEngine = Annotated[Engine, Depends(get_engine)]
StoreId = Annotated[int, Depends(get_store_id)]


@router.get("", response_model=StoreRecommendations)
def recommendations(engine: ApiEngine, store_id: StoreId):
    """Order list: every product of the served snapshot with its saved costs; no previews."""
    return store_recommendations(engine, store_id)
