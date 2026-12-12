import time


def wait_run(client, rid):
    for _ in range(100):
        result = client.get(f"/api/v1/agents/runs/{rid}").json()
        if result["status"] not in ["queued", "running"]:
            return result
        time.sleep(0.03)
    raise AssertionError("Run failed to finish within test deadline")


def test_chat_and_execution_events(client, monkeypatch):
    from backend.app.config import settings

    monkeypatch.setattr(settings, "agent_mode", "fallback")
    session = client.post("/api/v1/assistant/sessions").json()
    r = client.post(
        "/api/v1/assistant/query",
        json={"query": "Which products are low in stock?", "session_id": session["id"]},
    )
    assert r.status_code == 202
    result = wait_run(client, r.json()["id"])
    assert result["status"] == "completed" and result["mode"] == "fallback"
    assert result["state"]["completed_agents"] == ["inventory", "insights"]
    events = client.get(f"/api/v1/agents/runs/{result['id']}/events").json()
    assert any(e["event_type"] == "tool_completed" and e["duration_ms"] > 0 for e in events)
    messages = client.get(f"/api/v1/assistant/sessions/{session['id']}/messages").json()
    assert [m["role"] for m in messages] == ["user", "assistant"]
    assert "1 active products" in messages[-1]["content"]


def test_invalid_session_and_unknown_product(client):
    assert (
        client.post(
            "/api/v1/assistant/query", json={"query": "inventory", "session_id": "missing"}
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/v1/agents/runs", json={"query": "inventory", "product_id": 999}
        ).status_code
        == 422
    )
