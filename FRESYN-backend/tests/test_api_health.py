from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.dependencies import get_engine
from app.main import api as app


def test_database_health_on_postgresql(pg_engine):
    app.dependency_overrides[get_engine] = lambda: pg_engine
    try:
        response = TestClient(app).get("/api/v1/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok", "database": "ok"}
    finally:
        app.dependency_overrides.clear()


def test_database_health_does_not_disclose_connection_error():
    class UnavailableEngine:
        def connect(self):
            raise OperationalError("sensitive SQL", {"password": "sensitive value"}, Exception("connection failed"))

    app.dependency_overrides[get_engine] = UnavailableEngine
    try:
        response = TestClient(app).get("/api/v1/health")
        assert response.status_code == 503
        assert response.json() == {"error": {
            "code": "database_unavailable", "message": "Chưa kết nối được cơ sở dữ liệu.", "details": None,
        }}
        assert "sensitive" not in response.text
    finally:
        app.dependency_overrides.clear()


def test_unknown_route_has_standard_error():
    response = TestClient(app).get("/unknown")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_database_health_is_described_in_openapi():
    schema = TestClient(app).get("/openapi.json").json()
    operation = schema["paths"]["/api/v1/health"]["get"]
    assert "200" in operation["responses"] and "503" in operation["responses"]
