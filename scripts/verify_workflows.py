"""Verify real database workflows and optionally received LangSmith trace trees.

Fallback execution is never presented as live Gemini reasoning. This script writes
only local analytical artifacts and pending draft recommendations, never approvals.
"""

import argparse
import asyncio
import json
from datetime import datetime, timezone
from time import perf_counter

from langchain_core.tracers.langchain import wait_for_all_tracers
from sqlalchemy import select

from backend.app.config import ROOT, settings
from backend.app.database import SessionLocal
from backend.app.models.entities import AgentEvent, AgentRun
from backend.app.workflows.graph import create_run, execute_run

CASES = [
    ("inventory", "Show low-stock products", {"inventory", "insights"}),
    ("forecast", "Forecast Wireless Mouse demand for 7 days", {"forecasting", "insights"}),
    (
        "purchasing",
        "Prepare a purchasing plan for Wireless Mouse for 7 days",
        {"inventory", "forecasting", "restocking", "insights"},
    ),
    ("data", "Validate my sales dataset and inspect recent import previews", {"data"}),
]


async def verify_remote_traces(client, report):
    """Use the supported selective Runs API, not deprecated legacy read helpers."""
    projects = list(client.list_projects(name=settings.langsmith_project, limit=1))
    if not projects:
        report["limitations"].append("LangSmith project not found after trace flush.")
        return
    project_id = str(projects[0].id)
    fields = ["ID", "NAME", "RUN_TYPE", "METADATA", "END_TIME", "TRACE_ID", "ERROR"]
    for result in report["runs"]:
        remote = None
        tree = []
        for attempt in range(6):
            try:
                remote = await client.runs.retrieve(
                    result["run_id"], project_id=project_id, selects=fields
                )
                tree = [
                    run
                    async for run in client.runs.query(
                        project_ids=[project_id], trace_id=result["run_id"], selects=fields
                    )
                ]
                if remote.end_time and len(tree) > 1:
                    break
            except Exception:
                remote = None
            await asyncio.sleep(1)
        result["trace_received"] = bool(
            remote
            and remote.end_time
            and (remote.metadata or {}).get("workflow_run_id") == result["run_id"]
        )
        result["remote_llm_names"] = sorted({run.name for run in tree if run.run_type == "llm"})
        result["remote_llm_call_count"] = sum(run.run_type == "llm" for run in tree)
        result["remote_llm_error_count"] = sum(
            run.run_type == "llm" and bool(run.error) for run in tree
        )
        result["remote_tool_names"] = sorted({run.name for run in tree if run.run_type == "tool"})
        result["remote_node_names"] = sorted(
            {run.name for run in tree if run.name in report["covered_roles"]}
        )
        if remote:
            response = await client.runs.get_url(
                result["run_id"], project_id=project_id, trace_id=result["run_id"]
            )
            result["trace_url"] = response.url
        else:
            result["trace_url"] = None
        print(
            json.dumps(
                {
                    "run_id": result["run_id"],
                    "trace_received": result["trace_received"],
                    "remote_tools": result["remote_tool_names"],
                }
            )
        )
    report["langsmith_delivery_verified"] = all(
        run.get("trace_received")
        and set(run["tool_calls"]).issubset(set(run.get("remote_tool_names", [])))
        for run in report["runs"]
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--trace", action="store_true")
    parser.add_argument("--case", choices=[name for name, _, _ in CASES])
    args = parser.parse_args()
    if settings.llm_provider == "groq" and settings.agent_mode != "fallback" and not args.case:
        raise SystemExit(
            "Full Groq live benchmark is disabled to conserve quota. Use python -m scripts.verify_groq_smoke --confirm-live for one capped workflow."
        )
    expected_mode = "live" if settings.agent_mode == "live" else "fallback"
    if expected_mode == "fallback" and settings.agent_mode != "fallback":
        raise SystemExit("Choose AGENT_MODE=fallback or live explicitly before verification.")
    report = {
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_mode": expected_mode,
        "llm_provider": settings.llm_provider,
        "llm_model": settings.llm_model,
        "live_llm_verified": False,
        "live_gemini_verified": False,
        "langsmith_delivery_verified": False,
        "runs": [],
        "covered_roles": [],
        "limitations": [],
    }
    roles = set()
    for name, query, required in CASES:
        if args.case and name != args.case:
            continue
        with SessionLocal() as db:
            identifier = create_run(db, query, product_id=2, horizon=7)
        started = perf_counter()
        execute_run(identifier)
        with SessionLocal() as db:
            run = db.get(AgentRun, identifier)
            events = list(db.scalars(select(AgentEvent).where(AgentEvent.run_id == identifier)))
            completed = set(run.state.get("completed_agents", []))
            passed = (
                run.mode == expected_mode
                and run.status in ["completed", "awaiting_approval"]
                and required.issubset(completed)
            )
            if expected_mode == "live":
                passed = passed and not any(e.event_type == "fallback" for e in events)
            shared = False
            if name == "purchasing" and passed:
                outputs = run.state["tool_results"]
                f = outputs["forecast_demand"]["forecasts"][0]
                r = outputs["calculate_restocking"]["recommendations"][0]
                shared = r["forecast_id"] == f["id"] and run.state["approval_status"] == "pending"
                passed = passed and shared
            roles.update(e.agent for e in events)
            entry = {
                "case": name,
                "run_id": identifier,
                "mode": run.mode,
                "status": run.status,
                "completed_agents": sorted(completed),
                "execution_plan": run.state.get("execution_plan", []),
                "execution_path": run.state.get("completed_agents", []),
                "tool_calls": [e.tool for e in events if e.event_type == "tool_completed"],
                "event_count": len(events),
                "duration_seconds": round(perf_counter() - started, 4),
                "shared_forecast_verified": shared if name == "purchasing" else None,
                "passed": passed,
            }
            report["runs"].append(entry)
            print(json.dumps(entry))
    report["covered_roles"] = sorted(roles)
    report["workflow_checks_passed"] = all(r["passed"] for r in report["runs"]) and (
        bool(args.case) or len(roles) == 6
    )
    report["live_llm_verified"] = expected_mode == "live" and report["workflow_checks_passed"]
    report["live_gemini_verified"] = (
        settings.llm_provider == "gemini" and report["live_llm_verified"]
    )
    wait_for_all_tracers()
    if args.trace:
        from langsmith import Client

        client = Client(timeout_ms=15000)
        asyncio.run(verify_remote_traces(client, report))
    if expected_mode == "fallback":
        report["limitations"].append(
            "Fallback workflow evidence only. This script did not attempt Gemini inference; live supervisor reasoning is NOT verified."
        )
    if args.trace and expected_mode == "live":
        report["live_llm_verified"] = (
            report["live_llm_verified"]
            and report["langsmith_delivery_verified"]
            and all(
                run.get("remote_llm_call_count", 0) > 0
                and run.get("remote_llm_error_count", 0) == 0
                for run in report["runs"]
            )
        )
    report["live_gemini_verified"] = (
        settings.llm_provider == "gemini" and report["live_llm_verified"]
    )
    destination = ROOT / ("runtime" if args.case else "docs")
    destination.mkdir(exist_ok=True)
    output = (
        destination
        / f"{settings.llm_provider}_{expected_mode}{'_' + args.case if args.case else ''}_verification.json"
    )
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                k: report[k]
                for k in [
                    "execution_mode",
                    "covered_roles",
                    "workflow_checks_passed",
                    "live_llm_verified",
                    "live_gemini_verified",
                    "langsmith_delivery_verified",
                ]
            }
        )
    )
    return (
        0
        if report["workflow_checks_passed"]
        and (expected_mode != "live" or report["live_llm_verified"])
        and (not args.trace or report["langsmith_delivery_verified"])
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
