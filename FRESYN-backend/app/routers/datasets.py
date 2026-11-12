import asyncio
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Path, Request
from sqlalchemy.engine import Engine
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser
from python_multipart.exceptions import MultipartParseError

from app.config import Settings, get_settings
from app.dependencies import get_engine, get_runtime, get_store_id
from app.schemas.datasets import DatasetAccepted, DatasetStatus, RunAccepted, RunStatus
from app.schemas.errors import ErrorResponse
from app.services.csv_import import import_csv
from app.services.csv_reader import MAX_FILE_BYTES, CsvFileRejected
from app.services.datasets import active_dataset, dataset_status
from app.services.import_budget import ImportBudget, ImportTimedOut
from app.services.pipeline import retry, run_status

router = APIRouter(prefix="/api/v1/datasets", tags=["datasets"])
ApiEngine = Annotated[Engine, Depends(get_engine)]
StoreId = Annotated[int, Depends(get_store_id)]
DatasetId = Annotated[int, Path(gt=0, le=9223372036854775807)]
Runtime = Annotated[object, Depends(get_runtime)]
MAX_UPLOAD_BODY_BYTES = MAX_FILE_BYTES + 64 * 1024


class CompleteMultiPartParser(MultiPartParser):
    complete = False

    def on_end(self):
        self.complete = True


@router.post("", status_code=202, response_model=DatasetAccepted,
             responses={status: {"model": ErrorResponse} for status in (400, 408, 413)},
             openapi_extra={"requestBody": {"required": True, "content": {"multipart/form-data": {
                 "schema": {"type": "object", "required": ["file"], "additionalProperties": False,
                            "properties": {"file": {"type": "string", "format": "binary"}}}}}}})
async def upload(request: Request, background_tasks: BackgroundTasks, engine: ApiEngine, store_id: StoreId,
                 runtime: Runtime,
                 settings: Annotated[Settings, Depends(get_settings)]):
    budget = ImportBudget.start(settings.import_timeout_seconds)
    if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "multipart/form-data":
        raise CsvFileRejected("multipart_required")
    # Bound the whole body before parsing/spooling; Content-Length is untrusted.
    chunks, size = [], 0
    iterator = request.stream().__aiter__()
    while True:
        try:
            remaining = budget.remaining()
            chunk = await asyncio.wait_for(anext(iterator), timeout=remaining)
        except StopAsyncIteration:
            break
        except TimeoutError as error:
            raise ImportTimedOut("Upload body exceeded import budget") from error
        size += len(chunk)
        if size > MAX_UPLOAD_BODY_BYTES:
            raise CsvFileRejected("file_too_large")
        chunks.append(chunk)

    async def body():
        for chunk in chunks:
            budget.remaining()
            yield chunk
        # python-multipart.finalize() does not reject a truncated message.
        # Raise inside parse() so Starlette closes even unfinished file parts.
        if not parser.complete:
            raise MultiPartException("Incomplete multipart message")

    try:
        parser = CompleteMultiPartParser(request.headers, body(), max_files=1, max_fields=0)
        form = await parser.parse()
    except (MultiPartException, MultipartParseError, ValueError) as error:
        if isinstance(error, ImportTimedOut):
            raise
        raise CsvFileRejected("invalid_multipart") from error
    try:
        items = form.multi_items()
        if len(items) != 1 or items[0][0] != "file" or not isinstance(items[0][1], UploadFile):
            raise CsvFileRejected("single_file_required")
        file = items[0][1]
        if not file.filename or not file.filename.lower().endswith(".csv") or "\x00" in file.filename:
            raise CsvFileRejected("csv_extension_required")
        result = await run_in_threadpool(import_csv, engine, file.file, store_id=store_id,
                                         file_name=file.filename, budget=budget, check_owner=runtime.ensure_owner)
        background_tasks.add_task(runtime.submit, result.run_id)
        return {"dataset_id": result.dataset_id, "run_id": result.run_id, "status": result.status,
                "summary": {"rows": result.rows, "products": result.products,
                            "date_min": result.date_min, "date_max": result.date_max}}
    finally:
        await form.close()


@router.get("/active", response_model=DatasetStatus)
def active(engine: ApiEngine, store_id: StoreId):
    return active_dataset(engine, store_id)


@router.get("/{dataset_id}", response_model=DatasetStatus)
def status(dataset_id: DatasetId, engine: ApiEngine, store_id: StoreId):
    return dataset_status(engine, store_id, dataset_id)


@router.post("/{dataset_id}/runs", status_code=202, response_model=RunAccepted)
def retry_run(dataset_id: DatasetId, background_tasks: BackgroundTasks, engine: ApiEngine,
              store_id: StoreId, runtime: Runtime):
    result = retry(engine, store_id, dataset_id, check_owner=runtime.ensure_owner)
    background_tasks.add_task(runtime.submit, result["run_id"])
    return result


@router.get("/{dataset_id}/runs/{run_id}", response_model=RunStatus)
def get_run(dataset_id: DatasetId, run_id: DatasetId, engine: ApiEngine, store_id: StoreId):
    return run_status(engine, store_id, dataset_id, run_id)
