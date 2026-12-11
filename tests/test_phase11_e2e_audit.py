from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_full_urban_digital_twin_closed_loop():
    # 1. Verify root & health
    root_res = client.get("/")
    assert root_res.status_code == 200
    assert "ws_stream" in root_res.json()

    # 2. Verify Chandigarh 5 geo-zones (GeoJSON FeatureCollection)
    zones_res = client.get("/api/v1/geo/zones")
    assert zones_res.status_code == 200
    zones_payload = zones_res.json()
    zones = zones_payload.get("features") or zones_payload.get("zones") or []
    assert len(zones) == 5

    # 3. Step traffic simulation
    step_res = client.post("/api/v1/traffic/step?ticks=15&demand_multiplier=1.2")
    assert step_res.status_code == 200
    assert step_res.json()["data_origin"] == "simulated"

    # 4. Run 1h-3h HistGradientBoosting & IsolationForest predictions
    pred_res = client.post("/api/v1/predictions/run")
    assert pred_res.status_code == 200
    assert pred_res.json()["predictions_generated"] == 20
    assert pred_res.json()["data_origin"] == "ai_prediction"

    # 5. Execute multi-agent coordination under heatwave stress (verifies PGIMER hospital guardrail)
    agent_res = client.post("/api/v1/agents/cycle?scenario_stress=heatwave_peak")
    assert agent_res.status_code == 200
    agent_data = agent_res.json()
    assert agent_data["decisions_count"] >= 5
    assert any("BLOCKED_LOAD_SHED on CHD-Z2" in g for g in agent_data["guardrail_events"])

    # 6. Dispatch & resolve PostGIS emergency incident
    disp_res = client.post(
        "/api/v1/emergency/dispatch",
        json={
            "incident_type": "traffic_accident",
            "severity": 4,
            "latitude": 30.7333,
            "longitude": 76.7794,
        },
    )
    assert disp_res.status_code == 200
    ev_id = disp_res.json()["event_id"]
    res_close = client.post(f"/api/v1/emergency/{ev_id}/resolve")
    assert res_close.status_code == 200

    # 7. Confirm live WebSocket stream emits valid pulse
    with client.websocket_connect("/ws/urban-stream") as ws:
        pulse = ws.receive_json()
        assert pulse["type"] == "urban_twin_pulse"
        assert pulse["zones_count"] == 5
