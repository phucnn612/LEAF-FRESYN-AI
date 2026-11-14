from fastapi import FastAPI
from contextlib import asynccontextmanager
from starlette.concurrency import run_in_threadpool
from starlette.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import engine
from app.services.pipeline_runtime import PipelineRuntime

from app.api_errors import register_error_handlers
from app.routers.health import router as health_router
from app.routers.datasets import router as datasets_router
from app.routers.products import router as products_router
from app.routers.recommendations import router as recommendations_router
from app.schemas.errors import ErrorResponse

@asynccontextmanager
async def lifespan(app):
    settings = get_settings()
    runtime = None
    try:
        if settings.store_id is not None:
            runtime = await run_in_threadpool(PipelineRuntime(engine, settings.store_id).start)
        app.state.pipeline_runtime = runtime
        yield
    finally:
        app.state.pipeline_runtime = None
        if runtime is not None:
            await run_in_threadpool(runtime.close)


api = FastAPI(title="FRESYN API", version="0.1.0", lifespan=lifespan)
register_error_handlers(api)
api.include_router(health_router)
api_errors = {status: {"model": ErrorResponse} for status in (404, 409, 422, 500, 503)}
api.include_router(datasets_router, responses=api_errors)
api.include_router(products_router, responses=api_errors)
api.include_router(recommendations_router, responses=api_errors)


@api.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}


# Wrap the complete ASGI application so even unhandled 500 responses get CORS.
app = CORSMiddleware(api, allow_origins=get_settings().cors_origins,
                     allow_methods=["GET", "POST", "PUT"], allow_headers=["Content-Type"],
                     allow_credentials=False)
