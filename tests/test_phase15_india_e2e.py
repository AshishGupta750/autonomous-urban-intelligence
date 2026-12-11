from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_india_location_search():
    res = client.get("/api/v1/india/search?q=Dehri-on-Sone")
    assert res.status_code == 200
    data = res.json()
    assert data["count"] >= 1
    assert any("dehri" in r["name"].lower() or "bihar" in r["state"].lower() for r in data["results"])


def test_india_region_closed_loop_analysis():
    res = client.get("/api/v1/india/analyze?lat=28.6139&lon=77.2090&scenario_stress=monsoon_surge")
    assert res.status_code == 200
    data = res.json()
    assert "location" in data
    assert "overview" in data
    assert len(data["forecast_series"]) == 4
    assert len(data["problems_and_solutions"]) >= 1
    assert any("Waterlogging" in p["problem"] or "Flood" in p["domain"] for p in data["problems_and_solutions"])
    assert "power_grid" in data and len(data["power_grid"]["states"]) >= 10
    assert "river_basins" in data and len(data["river_basins"]) >= 4


def test_india_emergency_road_dispatch():
    res = client.post(
        "/api/v1/india/dispatch",
        json={
            "incident_type": "traffic_accident",
            "severity": 4,
            "latitude": 24.9076,
            "longitude": 84.1820,
            "location_name": "Dehri-on-Sone, Bihar",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["assigned_facility"] is not None
    assert data["estimated_eta_s"] > 0
    assert len(data["routes"]) >= 1
    assert data["routes"][0]["geometry"]["type"] == "LineString"
