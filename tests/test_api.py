from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from backend.src.api import server


@pytest.fixture
def client():
    return TestClient(server.app)


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"


def test_audit_returns_the_graph_result(client, monkeypatch):
    graph = MagicMock()
    graph.invoke.side_effect = lambda inputs: {
        **inputs,
        "final_status": "FAIL",
        "final_report": "One violation.",
        "compliance_results": [
            {"category": "Disclosure", "severity": "WARNING", "description": "No #ad tag."}
        ],
    }
    monkeypatch.setattr(server, "compliance_graph", graph)

    res = client.post("/audit", json={"video_url": "https://youtu.be/abc123"})

    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "FAIL"
    assert body["video_id"].startswith("vid_")
    assert body["compliance_results"][0]["category"] == "Disclosure"
    assert graph.invoke.call_args.args[0]["video_url"] == "https://youtu.be/abc123"


def test_audit_failure_returns_500_with_a_message(client, monkeypatch):
    graph = MagicMock()
    graph.invoke.side_effect = RuntimeError("Azure is down")
    monkeypatch.setattr(server, "compliance_graph", graph)

    res = client.post("/audit", json={"video_url": "https://youtu.be/abc123"})

    assert res.status_code == 500
    assert res.json() == {"detail": "Audit failed. Check the server logs."}


def test_audit_requires_a_video_url(client):
    assert client.post("/audit", json={}).status_code == 422
