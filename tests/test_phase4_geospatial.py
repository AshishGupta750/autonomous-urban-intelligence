from fastapi.testclient import TestClient

from backend.app.database.session import SessionLocal
from backend.app.main import app
from backend.app.services.osm_ingestion import ingest_city_geospatial_data

client = TestClient(app)


def test_osm_ingestion_and_city_summary():
    db = SessionLocal()
    try:
        result = ingest_city_geospatial_data(db=db, force_refresh=False)
        assert result["city"] == "Chandigarh"
        assert result["zones"] == 5
        assert result["roads"] > 500
        assert result["intersections"] > 300
    finally:
        db.close()

    resp = client.get("/api/v1/city/summary")
    assert resp.status_code == 200
    data = resp.json()
    assert data["zone_count"] == 5
    assert data["road_count"] > 500


def test_geojson_endpoints():
    for endpoint in [
        "/api/v1/geo/zones",
        "/api/v1/geo/roads?limit=50",
        "/api/v1/geo/intersections?limit=50",
        "/api/v1/geo/facilities",
    ]:
        resp = client.get(endpoint)
        assert resp.status_code == 200
        fc = resp.json()
        assert fc["type"] == "FeatureCollection"
        assert len(fc["features"]) > 0
        first = fc["features"][0]
        assert "geometry" in first and "properties" in first
