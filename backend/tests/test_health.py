"""Tests for the system health endpoint verifying PostgreSQL reporting."""
from fastapi.testclient import TestClient


def test_health_endpoint_reports_postgresql(client: TestClient):
    """Ensure /api/v1/health reports database_type as PostgreSQL."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["database_type"] == "PostgreSQL"
    assert "version" in data
    assert "status" in data


def test_root_endpoint_reports_postgresql(client: TestClient):
    """Ensure root endpoint / reports PostgreSQL backend."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data.get("database") == "PostgreSQL"
