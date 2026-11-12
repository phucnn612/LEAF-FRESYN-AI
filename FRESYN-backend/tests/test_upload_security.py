"""Adversarial HTTP uploads must fail before scheduling or database writes."""

import asyncio

from fastapi import BackgroundTasks
import pytest
from sqlalchemy import select
from starlette import formparsers
from starlette.requests import ClientDisconnect

from app.config import Settings
from app.models import Dataset, Product
from app.routers import datasets
from test_core_api import api, CSV, count_datasets, upload


def multipart(ending):
    return (b'--edge\r\nContent-Disposition: form-data; name="file"; filename="sales.csv"\r\n'
            b'Content-Type: text/csv\r\n\r\n' + CSV + ending)


@pytest.mark.parametrize("ending", [b"", b"\r\n--edge\r\n",
    b'\r\n--edge\r\nContent-Disposition: form-data; name="extra"'])
def test_truncated_multipart_rejects_entire_request(api, monkeypatch, ending):
    files = []
    spool = formparsers.SpooledTemporaryFile

    def track_file(*args, **kwargs):
        file = spool(*args, **kwargs)
        files.append(file)
        return file

    monkeypatch.setattr(formparsers, "SpooledTemporaryFile", track_file)
    response = api.client.post("/api/v1/datasets", content=multipart(ending),
        headers={"content-type": "multipart/form-data; boundary=edge"})
    assert response.status_code == 400, response.text
    assert response.json()["error"]["code"] == "file_rejected"
    assert count_datasets(api) == 0
    assert files and all(file.closed for file in files)


def test_complete_multipart_accepts_binary_mime_as_csv(api):
    response = api.client.post("/api/v1/datasets", content=multipart(b"\r\n--edge--\r\n"),
        headers={"content-type": "multipart/form-data; boundary=edge"})
    assert response.status_code == 202


@pytest.mark.parametrize("content", [b"PK\x03\x04zip", b"\x1f\x8bgzip", b"\x00binary",
    b"product_code,date,sale_qty,quantity_unit,customer_phone\nx,2026-11-01,1,kg,PRIVATE\n"])
def test_binary_archive_and_unexpected_columns_never_write(api, content):
    response = upload(api, content)
    assert response.status_code in (400, 422)
    assert "PRIVATE" not in response.text
    assert count_datasets(api) == 0


def test_sql_like_code_is_bound_data_and_filename_is_display_only(api):
    code = "x'); DROP TABLE product; --"
    response = upload(api, CSV.replace(b"001", code.encode()), filename="../../outside.csv")
    assert response.status_code == 202
    with api.engine.connect() as connection:
        assert connection.execute(select(Product.external_code).where(Product.store_id == api.store)).scalar_one() == code
        row = connection.execute(select(Dataset.file_name, Dataset.file_storage_key)
            .where(Dataset.store_id == api.store)).one()
        assert row == ("../../outside.csv", None)


def test_error_details_are_capped_without_echoing_source_values(api):
    body = b"product_code,date,sale_qty,quantity_unit\n" + b"PRIVATE,invalid,-1,kg\n" * 101
    response = upload(api, body)
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["total_errors"] > 100 and len(error["details"]) == 100
    assert "PRIVATE" not in response.text
    assert count_datasets(api) == 0


def test_chunked_body_limit_does_not_trust_content_length(monkeypatch):
    class Chunked:
        headers = {"content-type": "multipart/form-data; boundary=edge", "content-length": "1"}

        async def stream(self):
            yield b"12345"
            yield b"67890"
            raise AssertionError("Must stop reading at body limit")

    monkeypatch.setattr(datasets, "MAX_UPLOAD_BODY_BYTES", 8)
    with pytest.raises(datasets.CsvFileRejected, match="file_too_large"):
        asyncio.run(datasets.upload(Chunked(), BackgroundTasks(), None, 1, None, Settings(_env_file=None)))


def test_client_disconnect_before_body_complete_never_reaches_import(monkeypatch):
    class Disconnected:
        headers = {"content-type": "multipart/form-data; boundary=edge"}

        async def stream(self):
            yield b"--edge\r\n"
            raise ClientDisconnect()

    monkeypatch.setattr(datasets, "import_csv", lambda *a, **kw: pytest.fail("Import after disconnect"))
    with pytest.raises(ClientDisconnect):
        asyncio.run(datasets.upload(Disconnected(), BackgroundTasks(), None, 1, None, Settings(_env_file=None)))
