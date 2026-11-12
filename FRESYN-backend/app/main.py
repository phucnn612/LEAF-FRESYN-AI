from fastapi import FastAPI

from app.api_errors import register_error_handlers
from app.routers.health import router as health_router
from app.routers.datasets import router as datasets_router
from app.routers.products import router as products_router
from app.schemas.errors import ErrorResponse

app = FastAPI(title="FRESYN API", version="0.1.0")
register_error_handlers(app)
app.include_router(health_router)
api_errors = {status: {"model": ErrorResponse} for status in (404, 409, 422, 500, 503)}
app.include_router(datasets_router, responses=api_errors)
app.include_router(products_router, responses=api_errors)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
