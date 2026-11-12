from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.engine import Engine

from app.dependencies import get_engine
from app.schemas.errors import ErrorResponse
from app.schemas.health import DatabaseHealthResponse
from app.services.health import database_health

router = APIRouter(tags=["health"])


@router.get("/api/v1/health", response_model=DatabaseHealthResponse,
            responses={503: {"model": ErrorResponse}})
def health(engine: Annotated[Engine, Depends(get_engine)]):
    return database_health(engine)
