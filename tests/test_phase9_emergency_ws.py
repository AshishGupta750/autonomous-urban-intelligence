from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_emergency_dispatch_and_resolve():
    resp = client.post(
        "/api/v1/emergency/dispatch",
        json={
            "incident_type": "fire",
            "severity": "critical",
            "latitude": 30.7046,
            "longitude": 76.8013,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["event_id"] >= 1
    assert data["estimated_eta_s"] > 0
    assert data["assigned_facility"] is not None

    active = client.get("/api/v1/emergency/active")
    assert active.status_code == 200
    assert active.json()["count"] >= 1

    res = client.post(f"/api/v1/emergency/{data['event_id']}/resolve")
    assert res.status_code == 200
    assert res.json()["status"] == "resolved"


def test_websocket_urban_stream():
    with client.websocket_connect("/ws/urban-stream") as ws:
        msg = ws.receive_json()
        assert msg["type"] == "urban_twin_pulse"
        assert msg["city"] == "Chandigarh"
        assert msg["zones_count"] == 5
