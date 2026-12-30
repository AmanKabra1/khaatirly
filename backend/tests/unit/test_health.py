import pytest
from fastapi.testclient import TestClient

from app.api.v1 import health
from app.main import app


@pytest.mark.parametrize(("up", "code", "status"), [(True, 200, "ok"), (False, 503, "degraded")])
def test_health_reports_database_state(monkeypatch, up, code, status):
    monkeypatch.setattr(health, "database_is_up", lambda: up)

    response = TestClient(app).get("/v1/health")

    assert response.status_code == code
    assert response.json()["status"] == status
