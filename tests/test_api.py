from fastapi.testclient import TestClient

from app import pipeline
from app.api import app

pipeline.run()  # gold + demo data for /metrics
client = TestClient(app)


def test_health_and_metrics():
    assert client.get("/health").json() == {"status": "ok"}
    m = client.get("/metrics").json()
    assert m["total_orders"] == 240
    assert m["quality"]["passed"]


def test_ask():
    out = client.post("/ask", json={"question": "Which category has the highest revenue?"}).json()
    assert out["citations"]
    assert client.post("/ask", json={"question": "  "}).status_code == 422
