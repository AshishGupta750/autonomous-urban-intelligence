from fastapi.testclient import TestClient
from sqlalchemy import inspect

from backend.app.database.session import engine
from backend.app.main import app

client = TestClient(app)


def test_database_tables_exist():
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    expected_tables = {
        "cities",
        "geographical_zones",
        "roads",
        "intersections",
        "public_facilities",
        "traffic_observations",
        "weather_observations",
        "environmental_measurements",
        "energy_observations",
        "water_observations",
        "emergency_events",
        "ai_predictions",
        "agent_decisions",
        "simulation_sessions",
        "data_source_health",
    }
    assert expected_tables.issubset(tables), f"Missing tables: {expected_tables - tables}"


def test_health_endpoint():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "healthy"
    assert payload["database_connected"] is True
    assert payload["active_city"] == "Chandigarh"
    assert payload["advisory_only_mode"] is True


def test_city_summary_endpoint():
    response = client.get("/api/v1/city/summary")
    assert response.status_code == 200
    payload = response.json()
    assert payload["city_name"] == "Chandigarh"
    assert "zone_count" in payload
