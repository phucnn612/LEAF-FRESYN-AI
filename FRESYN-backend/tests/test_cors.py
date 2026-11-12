from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest
from starlette.middleware.cors import CORSMiddleware

from app.config import Settings
from app.dependencies import get_engine
from app.main import api as api_app, app as application
from app.services import pipeline
from test_core_api import api
from test_pipeline_integration import sample

ORIGIN = "http://localhost:5173"


@pytest.mark.parametrize("origin", ["*", "null", "https://*.example.com", "http://localhost/", "ftp://localhost",
    "https://user:pass@example.com", "http://localhost:99999", "http://localhost:",
    "http://localhost?", "http://localhost#", "http://local host"])
def test_cors_config_rejects_non_origins(origin):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, cors_origins=[origin])


def test_cors_config_accepts_json_environment_and_empty_list(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", '["https://frontend.example.com","http://[::1]:5173"]')
    assert Settings(_env_file=None).cors_origins == ["https://frontend.example.com", "http://[::1]:5173"]
    monkeypatch.setenv("CORS_ORIGINS", '[]')
    assert Settings(_env_file=None).cors_origins == []


@pytest.mark.parametrize("origin", [ORIGIN, "http://127.0.0.1:5173"])
@pytest.mark.parametrize("method", ["GET", "POST", "PUT"])
def test_preflight_accepts_explicit_local_origins_and_api_methods(origin, method):
    response = TestClient(application).options("/api/v1/datasets", headers={"Origin": origin,
        "Access-Control-Request-Method": method, "Access-Control-Request-Headers": "content-type"})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin
    assert "origin" in response.headers["vary"].lower()
    assert "access-control-allow-credentials" not in response.headers


@pytest.mark.parametrize("origin, method, header", [
    ("https://untrusted.example", "GET", "content-type"),
    ("http://localhost:5174", "GET", "content-type"),
    ("null", "GET", "content-type"),
    (ORIGIN, "DELETE", "content-type"), (ORIGIN, "PUT", "x-unsupported"),
])
def test_preflight_rejects_unlisted_origin_method_or_header(origin, method, header):
    response = TestClient(application).options("/api/v1/datasets", headers={"Origin": origin,
        "Access-Control-Request-Method": method, "Access-Control-Request-Headers": header})
    assert response.status_code == 400
    if origin != ORIGIN:
        assert "access-control-allow-origin" not in response.headers


def test_unlisted_simple_request_has_no_cors_permission():
    response = TestClient(application).get("/health", headers={"Origin": "https://untrusted.example"})
    assert response.status_code == 200  # CORS controls browser access, not authentication.
    assert "access-control-allow-origin" not in response.headers
    assert "access-control-allow-origin" not in TestClient(application).get("/health").headers


def test_custom_origin_and_disabled_origins():
    custom = "https://frontend.example.com"
    client = TestClient(CORSMiddleware(api_app, allow_origins=[custom]))
    assert client.get("/health", headers={"Origin": custom}).headers["access-control-allow-origin"] == custom
    assert "access-control-allow-origin" not in client.get("/health", headers={"Origin": ORIGIN}).headers
    disabled = TestClient(CORSMiddleware(api_app, allow_origins=[]))
    assert "access-control-allow-origin" not in disabled.get("/health", headers={"Origin": ORIGIN}).headers


def test_cors_survives_unhandled_500_without_disclosing_original_error(api):
    class BrokenEngine:
        def connect(self):
            raise RuntimeError("PRIVATE_CSV_MARKER")

    api_app.dependency_overrides[get_engine] = BrokenEngine
    response = TestClient(application, raise_server_exceptions=False).get("/api/v1/products", headers={"Origin": ORIGIN})
    assert response.status_code == 500
    assert response.headers["access-control-allow-origin"] == ORIGIN
    assert response.json()["error"]["code"] == "internal_error"
    assert "PRIVATE_CSV_MARKER" not in response.text


def test_cross_origin_backend_contract_upload_results_costs_retry_and_errors(api):
    client = TestClient(application, raise_server_exceptions=False)
    client.headers["Origin"] = ORIGIN

    def check(response, status):
        assert response.status_code == status, response.text
        assert response.headers["access-control-allow-origin"] == ORIGIN
        return response.json()

    check(client.get("/api/v1/datasets/active"), 404)
    bad = check(client.post("/api/v1/datasets", files={"file": ("bad.csv",
        b"product_code,date,sale_qty,quantity_unit\nx,2026-01-01,-1,kg\n", "text/csv")}), 422)
    assert bad["error"]["code"] == "csv_invalid"
    accepted = check(client.post("/api/v1/datasets", files={"file": ("sample.csv", sample(), "text/csv")}), 202)
    dataset, run = accepted["dataset_id"], accepted["run_id"]
    check(client.post(f"/api/v1/datasets/{dataset}/runs"), 409)
    assert check(client.get(f"/api/v1/datasets/{dataset}/runs/{run}"), 200)["status"] == "queued"
    pipeline.execute_run(api.engine, api.store, run)
    assert check(client.get("/api/v1/datasets/active"), 200)["active_run_id"] == run
    products = check(client.get("/api/v1/products"), 200)["products"]
    product = next(p for p in products if p["result_status"] != "unavailable")["product_id"]
    check(client.get(f"/api/v1/products/{product}/demand"), 200)
    check(client.get(f"/api/v1/products/{product}/stockouts"), 200)
    check(client.put(f"/api/v1/products/{product}/costs", json={"c_d": 1, "c_t": 3}), 200)
    result = check(client.get(f"/api/v1/products/{product}/recommendation"), 200)
    assert result["alpha"] == .75 and result["recommended_qty"] >= 0
    check(client.put(f"/api/v1/products/{product}/costs", json={"c_d": 0, "c_t": 3}), 422)
    retry = check(client.post(f"/api/v1/datasets/{dataset}/runs"), 202)
    pipeline.fail(api.engine, api.store, retry["run_id"], "pipeline_failed")
    assert check(client.get("/api/v1/datasets/active"), 200)["active_run_id"] == run
    check(client.get(f"/api/v1/products/{product}/scenarios"), 404)
