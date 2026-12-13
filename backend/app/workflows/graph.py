"""Bounded supervisor graph with real conditional delegation and observable events."""

import json
import logging
import re
from time import perf_counter
from uuid import UUID, uuid4

from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from sqlalchemy import select

from backend.app.agents.definitions import DEFINITIONS
from backend.app.agents.provider import LiveModeError, create_provider, provider_error_summary
from backend.app.config import settings
from backend.app.database import SessionLocal
from backend.app.models.entities import AgentEvent, AgentRun, ChatMessage, Product
from backend.app.tools.registry import make_tools
from backend.app.workflows.state import WorkflowState

logger = logging.getLogger("inventory.workflow")


def emit(run_id, agent, event_type, summary, started=None, tool=None, success=True):
    elapsed = round((perf_counter() - started) * 1000, 2) if started else 0
    with SessionLocal() as db:
        db.add(
            AgentEvent(
                run_id=run_id,
                agent=agent,
                event_type=event_type,
                summary=summary,
                tool=tool,
                duration_ms=elapsed,
                success=success,
            )
        )
        db.commit()
    logger.info(
        json.dumps(
            {
                "run_id": run_id,
                "agent": agent,
                "event_type": event_type,
                "tool": tool,
                "duration_ms": elapsed,
                "success": success,
            }
        )
    )


def fallback_plan(query):
    q = query.lower()
    if any(w in q for w in ["validat", "dataset", "import", "csv"]):
        return ["data"]
    if any(
        w in q
        for w in [
            "restock",
            "purchas",
            "reorder",
            "buy",
            "plan for",
            "what if",
            "what-if",
            "increases by",
            "scenario",
        ]
    ):
        return ["inventory", "forecasting", "restocking", "insights"]
    if any(w in q for w in ["forecast", "demand", "predict"]):
        return ["forecasting", "insights"]
    return ["inventory", "insights"]


def validate_next(agent, state):
    if agent not in [*DEFINITIONS.keys(), "finish"] or agent == "supervisor":
        raise ValueError("Invalid routing target")
    if agent == "restocking" and not {"inventory", "forecasting"}.issubset(
        state["completed_agents"]
    ):
        raise ValueError("Restocking needs inventory and forecast results")
    if agent == "insights" and not state["completed_agents"]:
        raise ValueError("Insights needs a completed specialist")
    if (
        agent == "insights"
        and state.get("execution_plan")
        and not (set(state["execution_plan"]) - {"insights"}).issubset(state["completed_agents"])
    ):
        raise ValueError("Insights requires all planned business specialists to complete")
    if agent in state["completed_agents"]:
        raise ValueError("Repeated completed agent rejected")
    if agent == "finish" and not state["completed_agents"]:
        raise ValueError("Cannot finish without data")


def build_graph(db, provider=None):
    def switch_fallback(state, agent, error):
        if settings.agent_mode == "live":
            summary = provider_error_summary(error)
            emit(state["run_id"], agent, "provider_failed", summary, success=False)
            raise LiveModeError(summary) from None
        state["mode"] = "fallback"
        state["warnings"].append(
            f"Live {agent} unavailable or invalid; deterministic fallback is active. No live reasoning claimed."
        )
        emit(
            state["run_id"],
            agent,
            "fallback",
            "Live service failed or returned an invalid action; using deterministic tools.",
            success=False,
        )

    def supervisor(state):
        started = perf_counter()
        state["iteration_count"] += 1
        if state["iteration_count"] > settings.max_agent_steps:
            state["errors"].append("Maximum supervisor step limit reached")
            state["current_agent"] = "finish"
            return state
        if state["mode"] == "live" and provider:
            try:
                catalog = [
                    {"id": p.id, "name": p.name}
                    for p in db.scalars(select(Product).where(Product.archived.is_(False)))
                ]
                decision = provider.route(state, catalog)
                validate_next(decision.next_agent, state)
                if decision.product_id is not None:
                    if decision.product_id not in {p["id"] for p in catalog}:
                        raise ValueError("Unknown product scope")
                    if (
                        state["product_id"] is not None
                        and state["product_id"] != decision.product_id
                    ):
                        raise ValueError("Cannot change requested product scope")
                    state["product_id"] = decision.product_id
                # Explicit horizon is established by the request; the model cannot silently override it.
                plan = state["execution_plan"] or decision.execution_plan
                if not plan or len(plan) != len(set(plan)):
                    raise ValueError("A nonempty nonrepeating execution plan is required")
                if "restocking" in plan and not {"inventory", "forecasting"}.issubset(plan):
                    raise ValueError("Purchasing plan lacks required specialists")
                if decision.next_agent == "finish" and not set(plan).issubset(
                    state["completed_agents"]
                ):
                    raise ValueError("Cannot finish before planned specialists complete")
                if decision.next_agent != "finish" and decision.next_agent not in plan:
                    raise ValueError("Selected agent is outside the execution plan")
                state["execution_plan"] = plan
                state["current_agent"] = decision.next_agent
                emit(state["run_id"], "supervisor", "routing", decision.action_summary, started)
                return state
            except Exception as error:
                switch_fallback(state, "supervisor", error)
        state["execution_plan"] = fallback_plan(state["user_query"])
        remaining = [a for a in state["execution_plan"] if a not in state["completed_agents"]]
        state["current_agent"] = remaining[0] if remaining else "finish"
        validate_next(state["current_agent"], state)
        emit(
            state["run_id"],
            "supervisor",
            "routing",
            f"Fallback delegation: {state['current_agent']}",
            started,
        )
        return state

    def specialist(agent):
        def node(state):
            started = perf_counter()
            emit(state["run_id"], agent, "started", DEFINITIONS[agent]["objective"])
            tools = make_tools(db, state)
            allowed = DEFINITIONS[agent]["tools"]
            if state["mode"] == "live" and provider:
                try:
                    calls = provider.select_tools(
                        agent,
                        DEFINITIONS[agent]["objective"],
                        [tools[name] for name in allowed],
                        {
                            "query": state["user_query"],
                            "product_id": state["product_id"],
                            "horizon": state["horizon"],
                            "results": state["tool_results"],
                        },
                    )
                    if len(calls) > 3:
                        raise ValueError("Tool call limit exceeded")
                    for call in calls:
                        if call["name"] not in allowed or call.get("args"):
                            raise ValueError("Tool allowlist or schema violation")
                except Exception as error:
                    switch_fallback(state, agent, error)
                    calls = []
            else:
                calls = []
            if not calls:
                name = (
                    "get_low_stock_products"
                    if agent == "inventory" and "low" in state["user_query"].lower()
                    else allowed[0]
                )
                if agent == "restocking" and any(
                    w in state["user_query"].lower()
                    for w in ["what if", "what-if", "scenario", "increases by"]
                ):
                    name = "simulate_scenario"
                calls = [{"name": name, "args": {}}]
            failed = False
            for call in calls:
                name = call["name"]
                if name in state["tool_results"]:
                    emit(
                        state["run_id"], agent, "tool_reused", "Reused identical result.", tool=name
                    )
                    continue
                for attempt in range(settings.max_agent_retries + 1):
                    step = perf_counter()
                    try:
                        output = tools[name].invoke({})
                        state["tool_results"][name] = output
                        emit(
                            state["run_id"],
                            agent,
                            "tool_completed",
                            "Calculated result available in run output.",
                            step,
                            name,
                        )
                        break
                    except (ValueError, RuntimeError) as e:
                        emit(
                            state["run_id"],
                            agent,
                            "tool_failed",
                            type(e).__name__,
                            step,
                            name,
                            False,
                        )
                        if attempt == settings.max_agent_retries:
                            state["errors"].append(f"{agent}: {str(e)[:150]}")
                            failed = True
                        else:
                            state["retry_count"] += 1
            if not failed:
                state["completed_agents"] = [*state["completed_agents"], agent]
            else:
                state["current_agent"] = "finish"
            if (
                agent == "restocking"
                and not failed
                and "calculate_restocking" in state["tool_results"]
            ):
                state["approval_status"] = "pending"
            if agent == "insights" and not failed:
                state["final_response"] = (
                    state["tool_results"].get("build_business_report", {}).get("summary", "")
                )
            emit(
                state["run_id"],
                agent,
                "completed" if not failed else "failed",
                "Specialist finished.",
                started,
                success=not failed,
            )
            return state

        return node

    graph = StateGraph(WorkflowState)
    graph.add_node("supervisor", supervisor)
    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges(
        "supervisor",
        lambda s: s["current_agent"],
        {**{a: a for a in DEFINITIONS if a != "supervisor"}, "finish": END},
    )
    for agent in DEFINITIONS:
        if agent == "supervisor":
            continue
        graph.add_node(agent, specialist(agent))
        graph.add_conditional_edges(
            agent,
            lambda s: "finish" if s["errors"] else "supervisor",
            {"finish": END, "supervisor": "supervisor"},
        )
    return graph.compile()


def execute_run(run_id, provider_override=None):
    run_started = perf_counter()
    with SessionLocal() as db:
        run = db.get(AgentRun, run_id)
        if not run:
            return
        run.status = "running"
        db.commit()
        mode = settings.execution_mode
        initial = run.state
        products = list(db.scalars(select(Product).where(Product.archived.is_(False))))
        pid = initial.get("product_id")
        if pid is None:
            matches = [p for p in products if p.name.lower() in run.query.lower()]
            if matches:
                pid = max(matches, key=lambda p: len(p.name)).id
        conversation = []
        if run.session_id:
            conversation = [
                {"role": m.role, "content": m.content[:3000]}
                for m in reversed(
                    list(
                        db.scalars(
                            select(ChatMessage)
                            .where(
                                ChatMessage.session_id == run.session_id,
                                ChatMessage.run_id != run_id,
                            )
                            .order_by(ChatMessage.id.desc())
                            .limit(8)
                        )
                    )
                )
            ]
            if pid is None and any(
                word in run.query.lower()
                for word in ("this product", "same product", "its demand", "it need")
            ):
                previous = db.scalars(
                    select(AgentRun)
                    .where(AgentRun.session_id == run.session_id, AgentRun.id != run_id)
                    .order_by(AgentRun.created_at.desc())
                ).first()
                if previous:
                    pid = previous.state.get("product_id")
        horizon = initial.get("horizon", 30)
        if "next week" in run.query.lower():
            horizon = 7
        match = re.search(r"\b(7|14|30|60|90)\s*days?\b", run.query, re.I)
        if match:
            horizon = int(match.group(1))
        state = WorkflowState(
            run_id=run.id,
            session_id=run.session_id,
            user_query=run.query,
            conversation_history=conversation,
            product_id=pid,
            horizon=horizon,
            mode=mode,
            llm_provider=settings.llm_provider,
            llm_model=settings.llm_model,
            execution_plan=[],
            completed_agents=[],
            current_agent="supervisor",
            tool_results={},
            warnings=[]
            if mode == "live"
            else [
                "Deterministic fallback: the provider is not configured or fallback was selected."
            ],
            errors=[],
            iteration_count=0,
            retry_count=0,
            approval_status="not_required",
            final_response="",
        )
        try:
            try:
                if mode == "live" and not settings.provider_configured and not provider_override:
                    raise LiveModeError("Live mode requires GEMINI_API_KEY in the root .env.")
                provider = provider_override or (create_provider() if mode == "live" else None)
            except Exception as error:
                if settings.agent_mode == "live":
                    raise LiveModeError(provider_error_summary(error)) from None
                provider = None
                state["mode"] = "fallback"
                state["warnings"].append(
                    "Provider initialization failed; deterministic fallback is active."
                )
            graph = build_graph(db, provider)
            state = graph.invoke(
                state,
                config={
                    "recursion_limit": settings.max_agent_steps * 2 + 3,
                    "run_name": "Inventory Assistant workflow",
                    "run_id": UUID(run_id),
                    "tags": [mode, "inventory-assistant"],
                    "metadata": {
                        "workflow_run_id": run_id,
                        "session_id": run.session_id,
                        "llm_provider": settings.llm_provider,
                        "llm_model": settings.llm_model,
                    },
                },
            )
            if not state["final_response"]:
                report = make_tools(db, state)["build_business_report"].invoke({})
                state["final_response"] = report["summary"]
            run.status = (
                "failed"
                if state["errors"]
                else ("awaiting_approval" if state["approval_status"] == "pending" else "completed")
            )
        except LiveModeError as error:
            db.rollback()
            state["errors"].append(str(error))
            run.status = "failed"
        except GraphRecursionError:
            state["errors"].append("Graph execution limit exceeded")
            run.status = "failed"
        except Exception:
            db.rollback()
            state["errors"].append("Workflow failed safely; inspect local execution events.")
            run.status = "failed"
        run.state = dict(state)
        run.mode = state["mode"]
        if run.session_id:
            db.add(
                ChatMessage(
                    session_id=run.session_id,
                    role="assistant",
                    content=state["final_response"]
                    or "Workflow failed. Review the execution events.",
                    run_id=run_id,
                )
            )
        # Publish terminal status, final event and chat reply atomically so pollers
        # never observe completion before its supporting evidence is committed.
        db.add(
            AgentEvent(
                run_id=run_id,
                agent="supervisor",
                event_type=run.status,
                summary="Workflow finished; human review is required for pending drafts.",
                duration_ms=round((perf_counter() - run_started) * 1000, 2),
                success=run.status != "failed",
            )
        )
        db.commit()


def create_run(db, query, session_id=None, product_id=None, horizon=30):
    identifier = str(uuid4())
    db.add(
        AgentRun(
            id=identifier,
            session_id=session_id,
            query=query,
            mode=settings.execution_mode,
            state={
                "product_id": product_id,
                "horizon": horizon,
                "mode": settings.execution_mode,
                "llm_provider": settings.llm_provider,
                "llm_model": settings.llm_model,
            },
        )
    )
    db.commit()
    return identifier
