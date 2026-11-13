"""Repeatable synthetic benchmark; only the fresyn_test database/role is allowed.

Run from FRESYN-backend. Each invocation creates and removes its own store.
smoke: real HTTP + ML (4 products x 100 days, 24 known stockout flags).
import73k: service import only (200 products x 365 days, daily data).
import73k-hourly: same size with 24 stockout flags (1,752,000 hourly rows).
"""

import argparse
import csv
from datetime import date, timedelta
from io import BytesIO, StringIO
import json
import math
import os
from pathlib import Path
import platform
import resource
import signal
import socket
import statistics
import subprocess
import sys
import tempfile
import time

import httpx
from sqlalchemy import create_engine, delete, select, text, update
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def synthetic(products, days, hourly):
    content = StringIO(newline="")
    writer = csv.writer(content)
    writer.writerow(["product_code", "date", "sale_qty", "quantity_unit"] +
                    ([f"hour_stockout_{h:02d}" for h in range(24)] if hourly else []))
    for product in range(products):
        for day in range(days):
            when = date(2025, 1, 1) + timedelta(days=day)
            writer.writerow([f"P{product:04d}", when.isoformat(), 10 + product % 5 + when.weekday(), "normalized"] +
                            ([0] * 24 if hourly else []))
    return content.getvalue().encode()


def latency(client, path):
    measurements = []
    for _ in range(20):
        start = time.perf_counter()
        response = client.get(path)
        response.raise_for_status()
        measurements.append((time.perf_counter() - start) * 1000)
    return {"requests": 20, "median_ms": round(statistics.median(measurements), 2),
            "p95_ms": round(sorted(measurements)[math.ceil(.95 * len(measurements)) - 1], 2)}


def http_smoke(raw_url, store, content):
    # Pass a bound socket to avoid picking a port that another process can claim.
    with socket.socket() as sock, tempfile.TemporaryDirectory(prefix="fresyn-be10-") as directory:
        sock.bind(("127.0.0.1", 0))
        sock.listen()
        env = {**os.environ, "DATABASE_URL": raw_url, "STORE_ID": str(store), "OMP_NUM_THREADS": "2",
               "CORS_ORIGINS": '["http://localhost:5173"]', "PYTHONPATH": str(ROOT)}
        process = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--fd", str(sock.fileno()),
            "--no-access-log", "--log-level", "warning"], cwd=directory, env=env,
            pass_fds=(sock.fileno(),), stdout=subprocess.DEVNULL)
        try:
            with httpx.Client(base_url=f"http://127.0.0.1:{sock.getsockname()[1]}", timeout=150,
                              headers={"Origin": "http://localhost:5173"}) as client:
                deadline = time.monotonic() + 20
                while True:
                    if process.poll() is not None:
                        raise RuntimeError("Benchmark API startup failed")
                    try:
                        if client.get("/api/v1/health", timeout=.5).status_code == 200:
                            break
                    except httpx.TransportError:
                        pass
                    if time.monotonic() >= deadline:
                        raise RuntimeError("Benchmark startup watchdog exceeded")
                    time.sleep(.05)
                start = time.perf_counter()
                response = client.post("/api/v1/datasets", files={"file": ("synthetic.csv", content, "text/csv")})
                response.raise_for_status()
                accepted_seconds = time.perf_counter() - start
                dataset, run = (response.json()[key] for key in ("dataset_id", "run_id"))
                deadline = time.monotonic() + 180
                while True:
                    state = client.get(f"/api/v1/datasets/{dataset}/runs/{run}")
                    state.raise_for_status()
                    status = state.json()["status"]
                    if status in ("succeeded", "failed"):
                        break
                    if time.monotonic() >= deadline:
                        raise RuntimeError("Benchmark pipeline watchdog exceeded; no SLA implied")
                    time.sleep(.02)
                if status != "succeeded":
                    raise RuntimeError("Benchmark pipeline failed")
                total_seconds = time.perf_counter() - start
                products = client.get("/api/v1/products").json()["products"]
                product = next(p["product_id"] for p in products if p["result_status"] == "available")
                recommendation = client.get(f"/api/v1/products/{product}/recommendation?c_d=1&c_t=3").json()
                # ML picks the primary per run by backtest (docs/03-Ky-thuat/Pipeline-hoc-may.md, mục 5).
                assert recommendation["method"] in {"lightgbm_quantile", "moving_average_7"}
                measurements = {"accepted_seconds": round(accepted_seconds, 3),
                    "upload_to_published_seconds": round(total_seconds, 3),
                    "method": recommendation["method"], "http_latency": {}}
                for name, path in {"health": "/api/v1/health", "products": "/api/v1/products",
                    "demand": f"/api/v1/products/{product}/demand", "stockouts": f"/api/v1/products/{product}/stockouts",
                    "recommendation": f"/api/v1/products/{product}/recommendation?c_d=1&c_t=3"}.items():
                    measurements["http_latency"][name] = latency(client, path)
        finally:
            process.terminate()
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                raise RuntimeError("Benchmark API required forced shutdown") from None
        # Uvicorn re-raises SIGTERM after graceful cleanup. This is expected.
        assert process.returncode in (0, -signal.SIGTERM), "Unexpected benchmark API exit"
        # Only one Python child is spawned per invocation; PostgreSQL is external.
        raw_rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        measurements["api_peak_rss_mib"] = round(raw_rss / (1024**2 if sys.platform == "darwin" else 1024), 1)
        return measurements


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=("smoke", "import73k", "import73k-hourly"), default="smoke")
    args = parser.parse_args()
    raw_url = os.environ.get("FRESYN_TEST_DATABASE_URL")
    if not raw_url:
        parser.error("Set FRESYN_TEST_DATABASE_URL explicitly; never uses DATABASE_URL or .env")
    url = make_url(raw_url)
    if (url.drivername, url.username, url.database) != ("postgresql+psycopg", "fresyn_test", "fresyn_test"):
        parser.error("Only postgresql+psycopg with fresyn_test database and role is allowed")
    # Force safe settings before importing app models, which create the default engine.
    os.environ["DATABASE_URL"] = raw_url
    os.environ["OMP_NUM_THREADS"] = "2"
    from app.models import (CostSetting, Dataset, DatasetProduct, ForecastQuantile, PipelineRun, Product,
                            RecoveredDemand, RunProduct, SalesDaily, SalesHourly, Store)
    from app.services.csv_import import import_csv
    from app.services.stores import create_store

    engine = create_engine(url)
    store = None
    try:
        with engine.connect() as connection:
            if tuple(connection.execute(text("SELECT current_database(), current_user")).one()) != ("fresyn_test", "fresyn_test"):
                raise RuntimeError("Connected database/role is not fresyn_test; refusing benchmark")
            postgres = connection.execute(text("SHOW server_version")).scalar_one()
        # Requires test migrations already applied by pytest/conftest.py.
        store = create_store(engine, name="BE-10 synthetic benchmark", timezone="Asia/Ho_Chi_Minh")
        products, days, hourly = (4, 100, True) if args.case == "smoke" else (200, 365, args.case.endswith("hourly"))
        content = synthetic(products, days, hourly)
        report = {"case": args.case, "python": platform.python_version(), "platform": platform.platform(),
                  "postgresql": postgres, "omp_num_threads": 2, "products": products, "days": days,
                  "rows": products * days, "hourly_flags": hourly, "csv_bytes": len(content)}
        if args.case == "smoke":
            report.update(http_smoke(raw_url, store, content))
        else:
            start = time.perf_counter()
            result = import_csv(engine, BytesIO(content), store_id=store, file_name="synthetic.csv")
            report.update(import_seconds=round(time.perf_counter() - start, 3), imported_rows=result.rows,
                process_peak_rss_mib=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss /
                    (1024**2 if sys.platform == "darwin" else 1024), 1))
        print(json.dumps(report, indent=2))
    finally:
        if store is not None:
            with engine.begin() as connection:
                datasets = select(Dataset.id).where(Dataset.store_id == store)
                products = select(Product.id).where(Product.store_id == store)
                connection.execute(update(Dataset).where(Dataset.store_id == store).values(is_active=False, active_run_id=None))
                for model in (ForecastQuantile, RecoveredDemand, RunProduct, SalesHourly, SalesDaily, DatasetProduct, PipelineRun):
                    connection.execute(delete(model).where(model.dataset_id.in_(datasets)))
                connection.execute(delete(CostSetting).where(CostSetting.product_id.in_(products)))
                connection.execute(delete(Dataset).where(Dataset.store_id == store))
                connection.execute(delete(Product).where(Product.store_id == store))
                connection.execute(delete(Store).where(Store.id == store))
        engine.dispose()


if __name__ == "__main__":
    main()
