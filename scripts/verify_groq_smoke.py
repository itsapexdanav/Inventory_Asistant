"""Opt-in ONE real Groq workflow, at most six provider requests and no retries.

Does not invoke the full live suite, reset data, approve drafts or print secrets.
"""

import argparse
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from langchain_core.tracers.langchain import wait_for_all_tracers
from sqlalchemy import select

from backend.app.agents.provider import create_provider
from backend.app.config import settings
from backend.app.database import SessionLocal
from backend.app.models.entities import AgentEvent, AgentRun
from backend.app.workflows.graph import create_run, execute_run
from scripts.verify_workflows import verify_remote_traces


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--confirm-live", action="store_true", help="Explicitly spend up to six inference requests"
    )
    parser.add_argument("--product-id", type=int, default=2)
    parser.add_argument("--request-limit", type=int, choices=range(1, 7), default=6)
    parser.add_argument("--output", type=Path, default=Path("runtime/groq_smoke_verification.json"))
    args = parser.parse_args()
    if not args.confirm_live:
        raise SystemExit("No inference called. Add --confirm-live for the capped smoke test.")
    if settings.llm_provider != "groq" or settings.agent_mode != "live":
        raise SystemExit("Requires LLM_PROVIDER=groq and AGENT_MODE=live.")
    provider = create_provider()
    provider.budget.limit = min(args.request_limit, settings.groq_max_calls_per_workflow)
    report = {
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        "llm_provider": "groq",
        "model": settings.llm_model,
        "request_limit": provider.budget.limit,
        "runs": [],
        "covered_roles": [],
        "limitations": [
            "One focused stock workflow only to conserve free quota. All six Groq agent roles and public hosting were not live-benchmarked."
        ],
    }
    started = perf_counter()
    with SessionLocal() as db:
        rid = create_run(db, "Show low-stock products", product_id=args.product_id, horizon=7)
    execute_run(rid, provider_override=provider)
    with SessionLocal() as db:
        run = db.get(AgentRun, rid)
        events = list(db.scalars(select(AgentEvent).where(AgentEvent.run_id == rid)))
        report["covered_roles"] = sorted({event.agent for event in events})
        entry = {
            "run_id": rid,
            "case": "focused_inventory",
            "mode": run.mode,
            "status": run.status,
            "execution_plan": run.state.get("execution_plan", []),
            "execution_path": run.state.get("completed_agents", []),
            "tool_calls": [event.tool for event in events if event.event_type == "tool_completed"],
            "fallback_event_count": sum(event.event_type == "fallback" for event in events),
            "duration_seconds": round(perf_counter() - started, 4),
            "passed": run.mode == "live"
            and run.status == "completed"
            and {"inventory", "insights"}.issubset(run.state.get("completed_agents", []))
            and not any(event.event_type == "fallback" for event in events),
        }
        report["runs"].append(entry)
    report["request_attempts"] = provider.budget.calls
    report["input_tokens"] = provider.budget.input_tokens
    report["output_tokens"] = provider.budget.output_tokens
    wait_for_all_tracers()
    if settings.langsmith_tracing and entry["passed"]:
        from langsmith import Client

        asyncio.run(verify_remote_traces(Client(timeout_ms=15000), report))
    report["live_llm_verified"] = bool(
        entry["passed"]
        and report.get("langsmith_delivery_verified")
        and entry.get("remote_llm_call_count") == report["request_attempts"]
        and entry.get("remote_llm_error_count") == 0
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["live_llm_verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
