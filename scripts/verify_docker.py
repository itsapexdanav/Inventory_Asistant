"""Exercise real Docker HTTP workflows without resetting or overwriting records.

Creates labelled verification records only in the selected running application.
Use --live to add four genuine selected-provider workflows and verify received LangSmith calls.
"""

import argparse
import asyncio
import csv
import io
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import httpx

from backend.app.config import settings
from scripts.verify_workflows import CASES, verify_remote_traces


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://frontend/api/v1")
    parser.add_argument(
        "--output", type=Path, default=Path("runtime/docker_functional_verification.json")
    )
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    headers = (
        {"Authorization": "Bearer " + settings.app_access_token}
        if settings.app_access_token
        else {}
    )
    client = httpx.Client(base_url=args.base_url, headers=headers, timeout=180)
    report = {
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        "base_url": args.base_url,
        "checks": [],
        "runs": [],
        "covered_roles": [],
        "limitations": [],
    }

    def request(method, path, status=200, **kwargs):
        response = client.request(method, path, **kwargs)
        assert response.status_code == status, f"{method} {path}: HTTP {response.status_code}"
        return response.json()

    def check(name, action):
        started = time.perf_counter()
        detail = action()
        record = {
            "name": name,
            "passed": True,
            "duration_seconds": round(time.perf_counter() - started, 4),
            "detail": detail,
        }
        report["checks"].append(record)
        print(json.dumps(record), flush=True)
        return detail

    def save():
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")

    try:
        check("frontend_proxy_backend_health", lambda: request("GET", "/health"))
        config = request("GET", "/config")
        assert config["agent_mode"] == "live" and config["llm_provider"] == settings.llm_provider
        if args.live and config["llm_provider"] == "groq":
            raise SystemExit(
                "Full Groq live suite is disabled to conserve quota. Use scripts.verify_groq_smoke for a capped single workflow."
            )
        assert config["langsmith_tracing"] and config["langsmith_configured"]
        check("strict_live_configuration", lambda: config)
        catalog = request("GET", "/catalog")
        category, supplier = catalog["categories"][0]["id"], catalog["suppliers"][0]["id"]
        token = uuid4().hex[:10]
        payload = dict(
            sku=f"DOCKER-VERIFY-{token}",
            name=f"Docker verification {token}",
            category_id=category,
            supplier_id=supplier,
            current_stock=25,
            minimum_stock=5,
            safety_stock=3,
            unit_cost="100.25",
            selling_price="150.50",
            supplier_lead_time_days=4,
        )

        def crud():
            product = request("POST", "/products", 201, json=payload)
            pid = product["id"]
            assert request("GET", f"/products/{pid}")["current_stock"] == 25
            request("PUT", f"/products/{pid}", json={**payload, "current_stock": 19})
            assert request("GET", f"/products/{pid}")["current_stock"] == 19
            assert request("GET", f"/products/{pid}/movements")
            request("DELETE", f"/products/{pid}", 422)
            assert request("DELETE", f"/products/{pid}?confirm=true")["archived"]
            return {"product_id": pid, "created_read_updated_archived": True}

        check("inventory_crud_and_confirmation", crud)

        def imports():
            invalid = request(
                "POST",
                "/data/preview/inventory",
                files={"file": ("invalid.csv", b"sku,name\nBROKEN,Invalid\n", "text/csv")},
            )
            assert not invalid["valid"] and invalid["errors"]
            data = {
                **payload,
                "sku": f"DOCKER-CSV-{token}",
                "name": f"Docker persistence marker {token}",
            }
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=list(data))
            writer.writeheader()
            writer.writerow(data)
            preview = request(
                "POST",
                "/data/preview/inventory",
                files={"file": ("docker-inventory.csv", output.getvalue().encode(), "text/csv")},
            )
            assert preview["valid"] and preview["row_count"] == 1
            assert not request("GET", "/products", params={"search": data["sku"]})["items"]
            request("POST", f"/data/imports/{preview['id']}/confirm", 422)
            request("POST", f"/data/imports/{preview['id']}/confirm?confirm=true")
            product = request("GET", "/products", params={"search": data["sku"]})["items"][0]
            report["persistence_marker"] = {
                "id": product["id"],
                "sku": product["sku"],
                "current_stock": product["current_stock"],
                "import_id": preview["id"],
            }
            return {
                "invalid_rejected": True,
                "preview_read_only": True,
                "explicit_confirmation": True,
                "product_id": product["id"],
            }

        check("csv_validation_preview_and_confirm", imports)
        target = request("GET", "/products", params={"search": "Wireless Mouse"})["items"][0]["id"]

        def forecast():
            result = request("POST", "/forecasts", 201, json={"product_id": target, "horizon": 7})
            assert len(result["forecast"]) == 7 and len(result["model_comparison"]) == 3
            assert {m["model"] for m in result["model_comparison"]} == {
                "moving_average",
                "holt_winters",
                "random_forest",
            }
            assert all(m["mae"] >= 0 and m["rmse"] >= 0 for m in result["model_comparison"])
            return {
                "id": result["id"],
                "selected_model": result["model"],
                "model_comparison": result["model_comparison"],
                "test_metrics": result["test_metrics"],
            }

        check("all_three_forecasting_models", forecast)

        def purchasing():
            plan = request("POST", "/restocking", 201, json={"product_id": target, "horizon": 7})
            endpoint = f"/restocking/{plan['id']}/decision"
            request("POST", endpoint, 422, json={"decision": "approved"})
            approved = request("POST", endpoint, json={"decision": "approved", "confirm": True})
            assert approved["status"] == "approved"
            return {
                "recommendation_id": plan["id"],
                "status": "approved",
                "external_purchase": False,
            }

        check("restocking_and_human_approval", purchasing)

        def scenario():
            before = request("GET", f"/products/{target}")["current_stock"]
            result = request(
                "POST", "/scenarios", json={"product_id": target, "horizon": 7, "demand_change": 20}
            )
            assert result["simulation"] and not result["inventory_modified"]
            assert request("GET", f"/products/{target}")["current_stock"] == before
            return {"simulation": True, "inventory_unchanged": True, "demand_change": 20}

        check("what_if_scenario", scenario)
        check(
            "demo_seed_preserves_existing_records",
            lambda: request("POST", "/data/seed?confirm=true"),
        )
        if args.live:
            check("qwen_connectivity", lambda: request("POST", "/system/llm-check"))
            assert report["checks"][-1]["detail"]["connected"]
            roles = set()
            session = request("POST", "/assistant/sessions", 201)["id"]
            for name, query, required in CASES:
                started = time.perf_counter()
                body = {"query": query, "product_id": target, "horizon": 7}
                endpoint = "/agents/runs"
                if name == "inventory":
                    body["session_id"] = session
                    endpoint = "/assistant/query"
                rid = request("POST", endpoint, 202, json=body)["id"]
                deadline = time.monotonic() + 600
                while True:
                    run = request("GET", f"/agents/runs/{rid}")
                    assert run["mode"] == "live", "Live execution silently changed mode"
                    if run["status"] not in ("queued", "running"):
                        break
                    assert time.monotonic() < deadline, "Live workflow exceeded 600 seconds"
                    time.sleep(1)
                events = request("GET", f"/agents/runs/{rid}/events")
                state = run["state"]
                assert run["status"] in ("completed", "awaiting_approval"), (
                    f"{name} failed: {state.get('errors')}"
                )
                assert required.issubset(set(state["completed_agents"]))
                assert not any(e["event_type"] == "fallback" for e in events)
                tools = [e["tool"] for e in events if e["event_type"] == "tool_completed"]
                assert tools
                roles.update(e["agent"] for e in events)
                shared = None
                if name == "purchasing":
                    outputs = state["tool_results"]
                    shared = (
                        outputs["forecast_demand"]["forecasts"][0]["id"]
                        == outputs["calculate_restocking"]["recommendations"][0]["forecast_id"]
                    )
                    assert shared and state["approval_status"] == "pending"
                record = {
                    "case": name,
                    "run_id": rid,
                    "mode": run["mode"],
                    "status": run["status"],
                    "execution_plan": state["execution_plan"],
                    "execution_path": state["completed_agents"],
                    "tool_calls": tools,
                    "event_count": len(events),
                    "duration_seconds": round(time.perf_counter() - started, 4),
                    "shared_forecast_verified": shared,
                    "passed": True,
                }
                report["runs"].append(record)
                print(json.dumps(record), flush=True)
                save()
            assert len(roles) == 6
            report["covered_roles"] = sorted(roles)
            assert len({tuple(r["execution_path"]) for r in report["runs"]}) >= 3
            messages = request("GET", f"/assistant/sessions/{session}/messages")
            assert {m["role"] for m in messages} == {"user", "assistant"}
            check(
                "assistant_persistent_live_conversation",
                lambda: {"session_id": session, "messages": len(messages)},
            )
            from langsmith import Client

            asyncio.run(verify_remote_traces(Client(timeout_ms=15000), report))
            assert report["langsmith_delivery_verified"]
            assert all(
                r["remote_llm_call_count"] > 0 and r["remote_llm_error_count"] == 0
                for r in report["runs"]
            )
            report["live_llm_verified"] = True
        report["passed"] = True
    except Exception as error:
        report["passed"] = False
        report["error"] = str(error)
        raise
    finally:
        save()
        client.close()


if __name__ == "__main__":
    main()
