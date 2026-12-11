from unittest.mock import patch
from fastapi.testclient import TestClient

from backend.app.database.session import SessionLocal
from backend.app.main import app
from backend.app.services.adapters.open_meteo import OpenMeteoWeatherAdapter
from backend.app.services.ingestion_orchestrator import run_telemetry_ingestion_cycle

client = TestClient(app)


def test_live_telemetry_ingestion_and_provenance():
    db = SessionLocal()
    try:
        summary = run_telemetry_ingestion_cycle(db)
        assert summary["city"] == "Chandigarh"
        assert summary["weather_records"] == 5
        assert summary["energy_records"] == 5
        assert summary["water_records"] == 5
    finally:
        db.close()

    resp = client.get("/api/v1/telemetry/latest")
    assert resp.status_code == 200
    zones = resp.json()["zones"]
    assert len(zones) == 5
    assert zones[0]["weather"]["data_origin"] in ("live", "delayed")
    assert zones[0]["energy"]["data_origin"] == "simulated"
    assert zones[0]["water"]["data_origin"] == "simulated"


def test_open_meteo_api_failure_uses_stale_fallback():
    """Verify API failure never invents random numbers and properly marks records STALE."""
    from backend.app.core.config import get_settings

    db = SessionLocal()
    try:
        city_cfg = get_settings().load_city_config()
        adapter = OpenMeteoWeatherAdapter()
        with patch("httpx.Client.get", side_effect=RuntimeError("Simulated Network Timeout")):
            records = adapter.fetch_records(db, city_cfg)
        assert len(records) == 5
        assert all(r.quality_status == "stale" for r in records)
        assert all(r.data_origin == "delayed" for r in records)
    finally:
        db.close()


def test_data_source_health_endpoint():
    resp = client.get("/api/v1/telemetry/sources/health")
    assert resp.status_code == 200
    providers = {p["provider_name"]: p for p in resp.json()}
    assert "OpenMeteo_Weather" in providers
    assert "OpenAQ_v3_CPCB" in providers
    assert "CEA_IndiaWRIS_Calibrated_Twin" in providers
