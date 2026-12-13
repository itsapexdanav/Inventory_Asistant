def test_inventory_crud_and_archive(client):
    payload = {
        "sku": "NEW-1",
        "name": "New product",
        "category_id": 1,
        "supplier_id": 1,
        "current_stock": 20,
        "minimum_stock": 5,
        "safety_stock": 3,
        "unit_cost": "50.25",
        "selling_price": "75.50",
        "supplier_lead_time_days": 4,
    }
    response = client.post("/api/v1/products", json=payload)
    assert response.status_code == 201
    pid = response.json()["id"]
    payload["current_stock"] = 10
    assert client.put(f"/api/v1/products/{pid}", json=payload).status_code == 200
    assert client.get(f"/api/v1/products/{pid}/movements").json()[-1]["quantity"] == 20
    assert client.delete(f"/api/v1/products/{pid}").status_code == 422
    assert client.delete(f"/api/v1/products/{pid}?confirm=true").json()["archived"]
    assert client.get("/api/v1/products").json()["total"] == 1


def test_forecast_and_report(client):
    r = client.post("/api/v1/forecasts", json={"product_id": 1, "horizon": 7})
    assert r.status_code == 201, r.text
    f = r.json()
    assert len(f["forecast"]) == 7 and len(f["model_comparison"]) == 3
    assert client.get(f"/api/v1/forecasts/{f['id']}/metrics").status_code == 200
    assert client.get("/api/v1/reports/forecasts/csv").text.startswith("run_id,")
    assert (
        client.post("/api/v1/forecasts", json={"product_id": 1, "category_id": 1}).status_code
        == 422
    )


def test_scenario_and_explicit_approval(client):
    plan = client.post("/api/v1/restocking", json={"product_id": 1, "horizon": 7}).json()
    endpoint = f"/api/v1/restocking/{plan['id']}/decision"
    assert client.post(endpoint, json={"decision": "approved"}).status_code == 422
    assert (
        client.post(endpoint, json={"decision": "approved", "confirm": True}).json()["status"]
        == "approved"
    )
    assert client.post(endpoint, json={"decision": "rejected", "confirm": True}).status_code == 422
    before = client.get("/api/v1/products/1").json()["current_stock"]
    result = client.post(
        "/api/v1/scenarios", json={"product_id": 1, "horizon": 7, "demand_change": 20}
    ).json()
    assert result["simulation"] and not result["inventory_modified"]
    assert result["adjusted"]["recommended_quantity"] >= result["original"]["recommended_quantity"]
    assert client.get("/api/v1/products/1").json()["current_stock"] == before


def test_public_production_demo_and_cors(client, monkeypatch):
    from backend.app.config import settings

    monkeypatch.setattr(settings, "app_env", "production")
    assert client.get("/api/v1/config").status_code == 200
    assert client.get("/api/v1/products").status_code == 200
    assert (
        client.get("/api/v1/config", headers={"Authorization": "Bearer obsolete-token"}).status_code
        == 200
    )
    created = client.post(
        "/api/v1/products",
        json={
            "sku": "PUBLIC-DEMO",
            "name": "Anonymous demo product",
            "category_id": 1,
            "supplier_id": 1,
            "unit_cost": "1.00",
            "selling_price": "2.00",
        },
    )
    assert created.status_code == 201
    response = client.options(
        "/api/v1/products",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert response.status_code == 200
    assert client.get("/api/v1/health").status_code == 200


def test_request_limit_and_size_safeguards(client, monkeypatch):
    from collections import deque
    from time import monotonic

    from backend.app.config import settings
    from backend.app.main import _requests

    monkeypatch.setattr(settings, "app_env", "production")
    _requests["testclient"] = deque([monotonic()] * 240)
    try:
        assert client.get("/api/v1/config").status_code == 429
    finally:
        _requests.clear()
    assert (
        client.post(
            "/api/v1/products", content="{}", headers={"content-length": str(7 * 1024 * 1024)}
        ).status_code
        == 413
    )


def test_local_provider_status_does_not_require_cloud_key(client, monkeypatch):
    from backend.app.config import settings

    monkeypatch.setattr(settings, "llm_provider", "ollama")
    monkeypatch.setattr(settings, "agent_mode", "live")
    monkeypatch.setattr(settings, "gemini_api_key", "")
    data = client.get("/api/v1/config").json()
    assert data["llm_provider"] == "ollama" and data["llm_model"] == settings.ollama_model
    assert data["llm_configured"] and data["agent_mode"] == "live"
    assert not data["gemini_configured"]
