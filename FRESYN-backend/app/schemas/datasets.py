from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel


class DatasetSummary(BaseModel):
    rows: int
    products: int
    date_min: date
    date_max: date


class DatasetAccepted(BaseModel):
    dataset_id: int
    run_id: int
    status: Literal["queued"]
    summary: DatasetSummary


class RunAccepted(BaseModel):
    dataset_id: int
    run_id: int
    status: Literal["queued"]


class RunStatus(BaseModel):
    run_id: int
    status: Literal["queued", "running", "succeeded", "failed"]
    step: str | None
    started_at: datetime | None
    finished_at: datetime | None
    error: str | None


class DatasetStatus(BaseModel):
    dataset_id: int
    file_name: str
    uploaded_at: datetime
    is_active: bool
    active_run_id: int | None
    summary: DatasetSummary
    run: RunStatus
