import pytest
from pydantic import ValidationError
from sqlalchemy import select

from backend.app.agents.provider import RouteDecision
from backend.app.config import settings
from backend.app.models.entities import AgentEvent, AgentRun
from backend.app.workflows.graph import create_run, execute_run, validate_next


@pytest.mark.parametrize(
    "query,agents",
    [
        ("Show low-stock products", ["inventory", "insights"]),
        ("Forecast Wireless Mouse demand for 7 days", ["forecasting", "insights"]),
        ("Prepare purchasing plan", ["inventory", "forecasting", "restocking", "insights"]),
        ("Validate dataset", ["data"]),
    ],
)
def test_distinct_fallback_routes(db, monkeypatch, query, agents):
    monkeypatch.setattr(settings, "agent_mode", "fallback")
    rid = create_run(db, query, product_id=1, horizon=7)
    execute_run(rid)
    db.expire_all()
    run = db.get(AgentRun, rid)
    assert run.state["completed_agents"] == agents and run.mode == "fallback"
    assert run.status in ["completed", "awaiting_approval"]
    events = list(db.scalars(select(AgentEvent).where(AgentEvent.run_id == rid)))
    assert any(e.duration_ms > 0 and e.event_type == "tool_completed" for e in events)


class FakeProvider:
    """Deterministic LLM test double; never described as real Gemini."""

    calls = []

    def route(self, state, catalog):
        next_agent = "finish" if "inventory" in state["completed_agents"] else "inventory"
        return RouteDecision(
            next_agent=next_agent,
            execution_plan=["inventory"],
            product_id=1,
            horizon=7,
            action_summary="Test double selects inventory only",
        )

    def select_tools(self, agent, prompt, tools, context):
        self.calls.append(agent)
        return [{"name": "get_product_details", "args": {}}]


def test_live_protocol_with_test_double(db, monkeypatch):
    monkeypatch.setattr(settings, "agent_mode", "live")
    monkeypatch.setattr(settings, "gemini_api_key", "test-double-only")
    provider = FakeProvider()
    rid = create_run(db, "Show this product", product_id=1, horizon=7)
    execute_run(rid, provider_override=provider)
    db.expire_all()
    run = db.get(AgentRun, rid)
    assert run.status == "completed" and run.mode == "live"
    assert provider.calls and "get_product_details" in run.state["tool_results"]


def test_tool_allowlist_violation_falls_back(db, monkeypatch):
    monkeypatch.setattr(settings, "agent_mode", "auto")
    monkeypatch.setattr(settings, "gemini_api_key", "test-double-only")

    class Bad(FakeProvider):
        def select_tools(self, *args):
            return [{"name": "execute_shell", "args": {}}]

    rid = create_run(db, "show inventory")
    execute_run(rid, provider_override=Bad())
    db.expire_all()
    run = db.get(AgentRun, rid)
    assert run.mode == "fallback" and "execute_shell" not in run.state["tool_results"]
    assert run.state["warnings"]


def test_invalid_routing_dependency_rejected():
    with pytest.raises(ValidationError):
        RouteDecision(next_agent="shell", execution_plan=[], action_summary="invalid")
    with pytest.raises(ValueError):
        validate_next("restocking", {"completed_agents": ["inventory"]})
    with pytest.raises(ValueError):
        validate_next("inventory", {"completed_agents": ["inventory"]})


def test_max_steps_enforced(db, monkeypatch):
    monkeypatch.setattr(settings, "agent_mode", "fallback")
    monkeypatch.setattr(settings, "max_agent_steps", 2)
    rid = create_run(db, "prepare purchasing plan", product_id=1, horizon=7)
    execute_run(rid)
    db.expire_all()
    run = db.get(AgentRun, rid)
    assert run.status == "failed" and "Maximum" in run.state["errors"][0]


def test_agent_failure_is_observable(db, monkeypatch):
    monkeypatch.setattr(settings, "agent_mode", "fallback")
    rid = create_run(db, "forecast demand", product_id=999)
    execute_run(rid)
    db.expire_all()
    run = db.get(AgentRun, rid)
    assert run.status == "failed" and run.state["errors"]
    assert any(
        not e.success for e in db.scalars(select(AgentEvent).where(AgentEvent.run_id == rid))
    )


def test_conversation_recalls_product_scope(db, monkeypatch):
    from backend.app.models.entities import ChatSession

    monkeypatch.setattr(settings, "agent_mode", "fallback")
    db.add(ChatSession(id="session"))
    db.commit()
    first = create_run(db, "Forecast Wireless Mouse demand for 7 days", session_id="session")
    execute_run(first)
    second = create_run(
        db, "Why does this product need restocking?", session_id="session", horizon=7
    )
    execute_run(second)
    db.expire_all()
    result = db.get(AgentRun, second)
    assert result.state["product_id"] == 1
    assert result.state["conversation_history"]


def test_what_if_query_creates_simulation_not_draft(db, monkeypatch):
    from sqlalchemy import func

    from backend.app.models.entities import Recommendation

    monkeypatch.setattr(settings, "agent_mode", "fallback")
    before = db.scalar(select(func.count()).select_from(Recommendation))
    rid = create_run(db, "What if demand increases by 20%?", product_id=1, horizon=7)
    execute_run(rid)
    db.expire_all()
    run = db.get(AgentRun, rid)
    assert run.status == "completed", run.state
    assert "simulate_scenario" in run.state["tool_results"]
    assert db.scalar(select(func.count()).select_from(Recommendation)) == before


def test_strict_live_failure_never_silently_falls_back(db, monkeypatch):
    monkeypatch.setattr(settings, "agent_mode", "live")
    monkeypatch.setattr(settings, "gemini_api_key", "test-double-only")

    class Denied(FakeProvider):
        def route(self, state, catalog):
            raise RuntimeError(
                "403 PERMISSION_DENIED: The Gemini API free tier is not available for this project."
            )

    rid = create_run(db, "show inventory")
    execute_run(rid, provider_override=Denied())
    db.expire_all()
    run = db.get(AgentRun, rid)
    assert run.mode == "live" and run.status == "failed"
    assert not run.state["completed_agents"]
    assert "no eligible free tier" in run.state["errors"][0]
    assert not any(
        e.event_type == "fallback"
        for e in db.scalars(select(AgentEvent).where(AgentEvent.run_id == rid))
    )


def test_strict_live_without_key_fails_before_provider_creation(db, monkeypatch):
    monkeypatch.setattr(settings, "agent_mode", "live")
    monkeypatch.setattr(settings, "gemini_api_key", "")
    rid = create_run(db, "show inventory")
    execute_run(rid)
    db.expire_all()
    run = db.get(AgentRun, rid)
    assert run.mode == "live" and run.status == "failed"
    assert "requires GEMINI_API_KEY" in run.state["errors"][0]
    assert not run.state["completed_agents"]
