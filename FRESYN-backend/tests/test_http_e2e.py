"""Real Uvicorn process + HTTP + ML + PostgreSQL; no frontend or ML mocks."""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import socket
import subprocess
import sys
import time

import httpx
import pytest
from sqlalchemy import func, select

from app.models import CostSetting, PipelineRun
from app.services import pipeline
from test_core_api import api
from test_pipeline_integration import sample


@pytest.fixture
def http_api(api, tmp_path):
    if os.name == "nt":
        pytest.skip("Inherited Uvicorn socket requires POSIX; ASGI tests remain portable")
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    sock.listen()
    base = f"http://127.0.0.1:{sock.getsockname()[1]}"
    logs = (tmp_path / "uvicorn.log").open("w+")
    env = {**os.environ, "DATABASE_URL": api.engine.url.render_as_string(hide_password=False),
           "STORE_ID": str(api.store), "OMP_NUM_THREADS": "2",
           "CORS_ORIGINS": '["http://localhost:5173"]',
           "PYTHONPATH": str(Path(__file__).resolve().parents[1])}
    process = None
    client = httpx.Client(base_url=base, timeout=15, headers={"Origin": "http://localhost:5173"})

    def start():
        nonlocal process
        # Empty cwd prevents loading a developer's .env in this isolated process.
        process = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--fd", str(sock.fileno()),
            "--no-access-log", "--log-level", "warning", "--timeout-graceful-shutdown", "5"],
            cwd=tmp_path, env=env, pass_fds=(sock.fileno(),), stdout=logs, stderr=logs)
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            assert process.poll() is None, "Uvicorn exited before startup"
            try:
                if client.get("/api/v1/health").status_code == 200:
                    return
            except httpx.TransportError:
                pass
            time.sleep(.05)
        pytest.fail("Uvicorn startup exceeded 15 seconds")

    def stop():
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)

    try:
        start()
        yield client, stop, start
    finally:
        stop()
        client.close()
        sock.close()
        logs.close()


def test_http_upload_ml_costs_concurrent_updates_and_restart(http_api, api):
    client, stop, start = http_api
    accepted = client.post("/api/v1/datasets", files={"file": ("sample.csv", sample(), "text/csv")})
    assert accepted.status_code == 202
    assert accepted.headers["access-control-allow-origin"] == "http://localhost:5173"
    dataset, run = (accepted.json()[key] for key in ("dataset_id", "run_id"))
    deadline = time.monotonic() + 30
    while True:
        state = client.get(f"/api/v1/datasets/{dataset}/runs/{run}").json()
        if state["status"] in ("succeeded", "failed"):
            break
        assert time.monotonic() < deadline, "Sample pipeline exceeded test watchdog"
        assert client.get("/api/v1/health").status_code == 200
        time.sleep(.05)
    assert state["status"] == "succeeded", state
    products = client.get("/api/v1/products").json()
    product = next(p["product_id"] for p in products["products"] if p["result_status"] != "unavailable")
    path = f"/api/v1/products/{product}"
    costs = [{"c_d": 1, "c_t": 3}, {"c_d": 3, "c_t": 1}]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda body: client.put(path + "/costs", json=body), costs))
    assert all(response.status_code == 200 for response in results)
    saved = client.get(path + "/costs").json()["costs"]
    assert saved in costs  # Last writer wins, never a torn pair.
    recommendation = client.get(path + "/recommendation").json()
    assert recommendation["costs"] == saved and recommendation["recommended_qty"] >= 0
    assert recommendation["alpha"] == saved["c_t"] / (saved["c_t"] + saved["c_d"])
    assert client.get(path + "/demand").json()["run_id"] == run
    assert client.get(path + "/stockouts").json()["run_id"] == run
    with api.engine.connect() as connection:
        assert connection.execute(select(func.count()).select_from(CostSetting)
            .where(CostSetting.product_id == product)).scalar_one() == 1
        assert connection.execute(select(func.count()).select_from(PipelineRun)
            .where(PipelineRun.dataset_id == dataset)).scalar_one() == 1
    rejected = client.post("/api/v1/datasets", files={"file": ("bad.csv", b"\x00", "text/csv")})
    assert rejected.status_code == 400
    assert client.get("/api/v1/datasets/active").json()["active_run_id"] == run
    # Persist a queued run without an executor to model work left by a stopped process.
    abandoned = pipeline.retry(api.engine, api.store, dataset)
    stop()
    start()
    state = client.get(f'/api/v1/datasets/{dataset}/runs/{abandoned["run_id"]}').json()
    assert state["status"] == "failed" and state["error"] == "process_interrupted"
    assert client.get("/api/v1/datasets/active").json()["active_run_id"] == run
    assert client.get(path + "/recommendation").json() == recommendation
