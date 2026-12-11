from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_run_predictions_and_provenance():
    resp = client.post("/api/v1/predictions/run")
    assert resp.status_code == 200
    data = resp.json()
    assert data["zones_evaluated"] == 5
    assert data["predictions_generated"] == 20
    assert data["data_origin"] == "ai_prediction"

    latest = client.get("/api/v1/predictions/latest?domain=flood")
    assert latest.status_code == 200
    preds = latest.json()["predictions"]
    assert len(preds) >= 5
    assert preds[0]["data_origin"] == "ai_prediction"
