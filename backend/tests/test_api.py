import json

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
FRAUD_LIKE = {"V1": -2.5, "V3": -3.0, "V4": 2.2, "V10": -2.8, "V12": 2.4, "V14": -3.2, "V17": -2.6}


def test_model_report():
    report = client.get("/api/model").json()
    assert report["roc_auc"] > 0.95 and 0 < report["fraud_rate"] < 0.05


def test_fraud_like_transaction_scores_higher():
    normal = client.post("/api/score", json={"Amount": 25.0, "features": {}}).json()
    fraud = client.post("/api/score", json={"Amount": 300.0, "features": FRAUD_LIKE}).json()
    assert fraud["probability"] > 0.9 > normal["probability"]
    assert fraud["flagged"] and not normal["flagged"]
    assert fraud["latency_ms"] < 50


def test_validation_rejects_negative_amount():
    assert client.post("/api/score", json={"Amount": -1}).status_code == 422


def test_stream_emits_scored_events_and_metrics_count_them():
    before = client.get("/api/metrics").json()["scored"]
    with client.stream("GET", "/api/stream", params={"rate": 200, "limit": 5}) as res:
        events = [json.loads(line[6:]) for line in res.iter_lines() if line.startswith("data: ")]
    assert len(events) == 5 and {"probability", "flagged", "latency_ms", "amount"} <= events[0].keys()
    after = client.get("/api/metrics").json()
    assert after["scored"] == before + 5 and after["latency_ms_p95"] >= after["latency_ms_p50"]
