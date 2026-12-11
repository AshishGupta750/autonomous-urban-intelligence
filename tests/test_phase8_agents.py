from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_multi_agent_cycle_and_guardrails():
    resp = client.post("/api/v1/agents/cycle?scenario_stress=monsoon_surge")
    assert resp.status_code == 200
    data = resp.json()
    assert data["session_id"] >= 1
    assert data["decisions_count"] >= 4
    assert any(d["agent_name"] == "DisasterAgent" for d in data["decisions"])
    assert any("COORDINATOR_ARBITRATION" in g for g in data["guardrail_events"])

    decisions = client.get("/api/v1/agents/decisions")
    assert decisions.status_code == 200
    assert decisions.json()["count"] >= 4
