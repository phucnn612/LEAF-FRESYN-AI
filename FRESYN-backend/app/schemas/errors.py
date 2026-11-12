from pydantic import BaseModel


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: list[dict] | dict | None = None
    total_errors: int | None = None
    total_conflicts: int | None = None


class ErrorResponse(BaseModel):
    error: ErrorDetail
