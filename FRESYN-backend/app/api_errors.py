import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Receive, Scope, Send

from app.services.csv_import import ProductUnitConflict, RunInProgress, StoreNotFound
from app.services.csv_reader import CsvFileRejected
from app.services.csv_validation import CsvInvalid
from app.services.errors import OwnershipLost, ServiceError
from app.services.import_budget import ImportTimedOut

logger = logging.getLogger(__name__)


class SanitizedServerError(RuntimeError):
    """Safe exception for Starlette to re-raise to the HTTP server logger."""


class SanitizeUnexpectedErrors:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        try:
            await self.app(scope, receive, send)
        except Exception as error:
            # ServerErrorMiddleware re-raises even after sending our 500 response.
            # Replace the exception before it gets there, including background errors.
            logger.error("Unhandled HTTP failure: %s", type(error).__name__)
            raise SanitizedServerError("Unhandled HTTP failure; details omitted") from None


def error_response(status: int, code: str, message: str, details=None, *, headers=None, **extra):
    return JSONResponse(status_code=status, headers=headers, content={"error": {
        "code": code, "message": message, "details": details, **extra,
    }})


def register_error_handlers(app: FastAPI):
    app.add_middleware(SanitizeUnexpectedErrors)

    @app.exception_handler(OwnershipLost)
    async def ownership_lost(request: Request, error: OwnershipLost):
        return error_response(503, "pipeline_unavailable", "Bộ xử lý đã mất quyền sở hữu cửa hàng; cần khởi động lại.")

    @app.exception_handler(ServiceError)
    async def service_error(request: Request, error: ServiceError):
        statuses = {"not_found": 404, "run_not_ready": 409, "run_failed": 409,
                    "cost_invalid": 422, "database_unavailable": 503, "store_not_configured": 503,
                    "pipeline_unavailable": 503}
        return error_response(statuses.get(error.code, 500), error.code, error.message, error.details)

    @app.exception_handler(CsvFileRejected)
    async def rejected(request: Request, error: CsvFileRejected):
        status = 413 if error.reason == "file_too_large" else 400
        return error_response(status, "file_rejected", "Tệp CSV bị từ chối.", {"reason": error.reason})

    @app.exception_handler(CsvInvalid)
    async def invalid(request: Request, error: CsvInvalid):
        return error_response(422, "csv_invalid", f"Tệp có {error.total_errors} lỗi cần sửa.",
                              error.details, total_errors=error.total_errors)

    @app.exception_handler(ProductUnitConflict)
    async def conflict(request: Request, error: ProductUnitConflict):
        return error_response(409, "product_unit_conflict",
                              "Đơn vị của mã sản phẩm khác dữ liệu đã công bố. Hãy đối soát mã và đơn vị tại nguồn trước khi tải lại.",
                              error.details, total_conflicts=error.total_conflicts)

    @app.exception_handler(RunInProgress)
    async def busy(request: Request, error: RunInProgress):
        return error_response(409, "run_in_progress", "Cửa hàng đang có một lượt chờ hoặc đang xử lý.")

    @app.exception_handler(StoreNotFound)
    async def missing_store(request: Request, error: StoreNotFound):
        return error_response(404, "not_found", "Cửa hàng chưa được khởi tạo.")

    @app.exception_handler(ImportTimedOut)
    async def import_timeout(request: Request, error: ImportTimedOut):
        return error_response(408, "import_timeout", "Tệp chưa được tiếp nhận vì quá thời gian xử lý. Hãy thử lại với tệp nhỏ hơn.")

    @app.exception_handler(RequestValidationError)
    async def validation(request: Request, error: RequestValidationError):
        # Do not echo user input, uploaded bytes or exception context.
        details = [{"field": ".".join(str(part) for part in item["loc"]), "code": item["type"]}
                   for item in error.errors()[:100]]
        cost_error = ((request.method == "PUT" and request.url.path.endswith("/costs"))
                      or any(item["loc"][:2] in (("query", "c_d"), ("query", "c_t")) for item in error.errors()))
        return error_response(422, "cost_invalid" if cost_error else "request_invalid",
                              "Thông tin yêu cầu không hợp lệ.", details)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, error: HTTPException):
        code = "not_found" if error.status_code == 404 else "request_invalid"
        return error_response(error.status_code, code, "Không tìm thấy tài nguyên." if code == "not_found" else "Yêu cầu không hợp lệ.", headers=error.headers)

    @app.exception_handler(Exception)
    async def unexpected(request: Request, error: Exception):
        # SQLAlchemy exceptions can contain SQL parameters: log only the type.
        logger.error("Unhandled API failure: %s", type(error).__name__)
        return error_response(500, "internal_error", "Đã xảy ra lỗi nội bộ.")
