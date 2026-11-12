"""Docker delivery smoke: requires database AND role fresyn_test; cleans its own store."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from sqlalchemy import create_engine, delete, select, text, update
from app.models import (CostSetting, Dataset, DatasetProduct, ForecastQuantile, PipelineRun,
                        Product, RecoveredDemand, RunProduct, SalesDaily, SalesHourly, Store)
from app.services.pipeline import claim, retry

engine = create_engine(os.environ["DATABASE_URL"])
with engine.connect() as connection:
    assert tuple(connection.execute(text("SELECT current_database(), current_user")).one()) == ("fresyn_test", "fresyn_test")
store_id, process = None, None


def request(path, data=None, headers=None, method=None):
    with urlopen(Request("http://127.0.0.1:8000" + path, data=data, headers={"Origin": "http://localhost:5173", **(headers or {})}, method=method), timeout=15) as response:
        assert response.headers["Access-Control-Allow-Origin"] == "http://localhost:5173"
        return response.status, json.load(response)


def start():
    process = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                                "--port", "8000", "--log-level", "warning", "--no-access-log"],
        env={**os.environ, "STORE_ID": str(store_id)}, stdout=subprocess.DEVNULL)
    for _ in range(100):
        if process.poll() is not None:
            raise RuntimeError("API startup failed")
        try:
            if request("/api/v1/health")[0] == 200:
                return process
        except URLError:
            pass
        time.sleep(.1)
    process.kill()
    process.wait()
    raise RuntimeError("API startup timeout")


def stop(process):
    process.terminate()
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def wait_run(dataset_id, run_id):
    for _ in range(200):
        _, run = request(f"/api/v1/datasets/{dataset_id}/runs/{run_id}")
        if run["status"] in ("failed", "succeeded"):
            assert run["status"] == "succeeded", run
            return
        time.sleep(.1)
    raise RuntimeError("Pipeline timeout in smoke")


try:
    output = subprocess.check_output([sys.executable, "-m", "app.init_store", "--name", "BE11 Docker smoke",
                                      "--timezone", "Asia/Ho_Chi_Minh"], text=True)
    store_id = int(re.search(r"STORE_ID=(\d+)", output).group(1))
    process = start()
    for origin, expected in [("http://localhost:5173", 200), ("https://untrusted.example", 400)]:
        preflight = Request("http://127.0.0.1:8000/api/v1/products/1/costs", method="OPTIONS",
            headers={"Origin": origin, "Access-Control-Request-Method": "PUT",
                     "Access-Control-Request-Headers": "content-type"})
        try:
            with urlopen(preflight, timeout=15) as response:
                assert response.status == expected
                assert response.headers["Access-Control-Allow-Origin"] == origin
        except HTTPError as error:
            with error:
                assert error.code == expected == 400
                assert "Access-Control-Allow-Origin" not in error.headers
    invalid = ("product_code,date,sale_qty,quantity_unit\n" + "🍎" * 257 + ",2026-11-01,1,normalized\n").encode()
    invalid_body = (b'--smoke\r\nContent-Disposition: form-data; name="file"; filename="invalid.csv"\r\n'
                    b'Content-Type: text/csv\r\n\r\n' + invalid + b'\r\n--smoke--\r\n')
    try:
        request("/api/v1/datasets", invalid_body, {"Content-Type": "multipart/form-data; boundary=smoke"})
        raise AssertionError("Long UTF-8 product code was accepted")
    except HTTPError as error:
        with error:
            assert error.code == 422
            assert error.headers["Access-Control-Allow-Origin"] == "http://localhost:5173"
            payload = json.load(error)["error"]
        assert payload["code"] == "csv_invalid"
        assert payload["details"] == [{"row": 2, "column": "product_code", "code": "product_code_too_long"}]
    content = Path("/smoke/sample.csv").read_bytes()
    body = (b'--smoke\r\nContent-Disposition: form-data; name="file"; filename="sample.csv"\r\n'
            b'Content-Type: text/csv\r\n\r\n' + content + b'\r\n--smoke--\r\n')
    status, accepted = request("/api/v1/datasets", body, {"Content-Type": "multipart/form-data; boundary=smoke"})
    assert status == 202
    dataset_id, run_id = accepted["dataset_id"], accepted["run_id"]
    wait_run(dataset_id, run_id)
    _, products = request("/api/v1/products")
    product = next(row for row in products["products"] if row["result_status"] != "unavailable")
    path = f'/api/v1/products/{product["product_id"]}/recommendation'
    _, result = request(path + "?c_d=1&c_t=3")
    assert result["alpha"] == .75 and result["recommended_qty"] >= 0 and result["run_id"] == run_id
    equal = request(path + "?c_d=1&c_t=1")[1]
    huge = request(path + "?c_d=1e308&c_t=1e308")[1]
    assert huge["alpha"] == equal["alpha"] == .5
    assert huge["recommended_qty"] == equal["recommended_qty"]
    demand = request(f'/api/v1/products/{product["product_id"]}/demand')[1]
    assert demand["days"] and all(row["stockout_hours"] is not None for row in demand["days"])
    assert request(path)[1]["recommended_qty"] is None  # Preview did not save.
    _, new = request(f"/api/v1/datasets/{dataset_id}/runs", b"")
    wait_run(dataset_id, new["run_id"])
    assert request("/api/v1/datasets/active")[1]["active_run_id"] == new["run_id"]
    assert request(f"/api/v1/datasets/{dataset_id}/runs/{run_id}")[1]["status"] == "succeeded"
    # Simulate a committed running run whose process stopped before publication.
    interrupted = retry(engine, store_id, dataset_id)
    claim(engine, store_id, interrupted["run_id"])
    stop(process)
    process = start()
    interrupted_status = request(f'/api/v1/datasets/{dataset_id}/runs/{interrupted["run_id"]}')[1]
    assert interrupted_status["status"] == "failed" and interrupted_status["error"] == "process_interrupted"
    assert request("/api/v1/datasets/active")[1]["active_run_id"] == new["run_id"]
    print("BE-11 Docker HTTP + CORS/preflight/errors + UTF-8 rejection + real ML + retry + restart + PostgreSQL smoke passed")
finally:
    if process is not None:
        stop(process)
    if store_id is not None:
        with engine.begin() as connection:
            datasets = select(Dataset.id).where(Dataset.store_id == store_id)
            products = select(Product.id).where(Product.store_id == store_id)
            connection.execute(update(Dataset).where(Dataset.store_id == store_id).values(is_active=False, active_run_id=None))
            for model in (ForecastQuantile, RecoveredDemand, RunProduct, SalesHourly, SalesDaily, DatasetProduct, PipelineRun):
                connection.execute(delete(model).where(model.dataset_id.in_(datasets)))
            connection.execute(delete(CostSetting).where(CostSetting.product_id.in_(products)))
            connection.execute(delete(Dataset).where(Dataset.store_id == store_id))
            connection.execute(delete(Product).where(Product.store_id == store_id))
            connection.execute(delete(Store).where(Store.id == store_id))
    engine.dispose()
