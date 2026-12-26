from fastapi.testclient import TestClient
from app.core import Settings
from app.main import create_app

def make_app():
    return create_app(Settings(_env_file=None,database_url="sqlite+aiosqlite:///:memory:",redis_url=None,mt5_enabled=False))

def test_liveness_and_readiness():
    with TestClient(make_app()) as client:
        assert client.get("/api/v1/health/live").json()=={"status":"alive"}
        ready=client.get("/api/v1/health/ready").json()
        assert ready["trading_enabled"] is False
        assert ready["dependencies"]["database"]["status"]=="connected"
        assert ready["dependencies"]["mt5"]["status"]=="disabled"

def test_symbols_fail_closed_without_broker():
    with TestClient(make_app()) as client:
        response=client.get("/api/v1/mt5/symbols")
        assert response.status_code==503
        assert "simulated symbols are never returned" in response.json()["detail"]
