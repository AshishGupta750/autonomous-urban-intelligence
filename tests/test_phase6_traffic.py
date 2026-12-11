from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_traffic_simulation_step_and_state():
    resp = client.post("/api/v1/traffic/step?ticks=20&demand_multiplier=1.2")
    assert resp.status_code == 200
    data = resp.json()
    assert data["monitored_edges"] > 0
    assert data["data_origin"] == "simulated"
    assert 0.0 <= data["avg_congestion_index"] <= 1.0

    state_resp = client.get("/api/v1/traffic/state?limit=15")
    assert state_resp.status_code == 200
    state = state_resp.json()
    assert len(state["corridors"]) > 0
    assert state["corridors"][0]["data_origin"] == "simulated"


def test_traffic_signal_override_actuation():
    ov_resp = client.post(
        "/api/v1/traffic/signals/override",
        json={"tls_id": "sector17_madhya_marg", "green_duration_s": 65.0},
    )
    assert ov_resp.status_code == 200
    ov = ov_resp.json()
    assert ov["new_green_duration_s"] == 65.0
    assert "tls_id" in ov
