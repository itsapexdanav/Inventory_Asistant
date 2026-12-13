"""Provider configuration, native tool protocol and bounded context regressions."""

from types import SimpleNamespace

import pytest

from backend.app.agents.context import compact, routing_context
from backend.app.agents.provider import (
    ModelProvider,
    OllamaProvider,
    RouteDecision,
    create_provider,
)
from backend.app.config import Settings, settings


def test_local_provider_does_not_require_gemini_key(monkeypatch):
    monkeypatch.setattr(settings, "llm_provider", "ollama")
    monkeypatch.setattr(settings, "gemini_api_key", "")
    provider = create_provider()
    assert isinstance(provider, OllamaProvider)
    assert provider.model.model == settings.ollama_model
    assert provider.model.reasoning is False
    assert settings.provider_configured


def test_unsupported_provider_rejected():
    with pytest.raises(ValueError):
        Settings(_env_file=None, llm_provider="unknown")


def test_compaction_preserves_full_state_and_references():
    original = {
        "forecast": [{"date": str(i), "quantity": i} for i in range(90)],
        "id": "forecast-1",
        "total_demand": 123,
        "products": [{"id": i} for i in range(60)],
    }
    result = compact(original)
    assert result["forecast"]["point_count"] == 90
    assert result["id"] == "forecast-1" and result["total_demand"] == 123
    assert result["products"]["total_items"] == 60
    assert len(original["forecast"]) == 90 and len(original["products"]) == 60


def test_recent_conversation_context_retains_eight_messages():
    messages = [{"content": str(i)} for i in range(12)]
    result = routing_context({"conversation_history": messages})
    assert [m["content"] for m in result["conversation_history"]] == [str(i) for i in range(4, 12)]


def test_supervisor_repair_is_bounded_and_model_driven():
    class Double(ModelProvider):
        calls = 0

        def structured_route(self, messages, state, eligible):
            self.calls += 1
            return RouteDecision(
                next_agent="inventory",
                execution_plan=["inventory"] if self.calls == 1 else ["inventory", "insights"],
                product_id=1,
                horizon=7,
                action_summary="Test double route",
            )

    provider = Double()
    state = {
        "completed_agents": [],
        "execution_plan": [],
        "product_id": 1,
        "horizon": 7,
        "retry_count": 0,
        "user_query": "Show stock levels",
    }
    result = provider.route(state, [{"id": 1, "name": "Mouse"}])
    assert result.execution_plan == ["inventory", "insights"]
    assert provider.calls == 2 and state["retry_count"] == 1


def test_ollama_native_schema_constrains_permissions_not_objective_plan():
    captured = {}

    class FakeModel:
        def with_structured_output(self, schema, method):
            captured["schema"] = schema
            return SimpleNamespace(
                invoke=lambda messages: {
                    "next_agent": "forecasting",
                    "execution_plan": ["inventory", "forecasting", "restocking", "insights"],
                    "product_id": 2,
                    "horizon": 7,
                    "action_summary": "Forecast next",
                }
            )

    provider = OllamaProvider.__new__(OllamaProvider)
    provider.model = FakeModel()
    state = {
        "product_id": 2,
        "horizon": 7,
        "execution_plan": ["inventory", "forecasting", "restocking", "insights"],
    }
    decision = provider.structured_route([], state, ["forecasting"])
    assert captured["schema"]["properties"]["next_agent"]["enum"] == ["forecasting"]
    assert decision.product_id == 2 and decision.horizon == 7
    assert decision.execution_plan == state["execution_plan"]


def test_insights_waits_for_all_planned_shared_results():
    from backend.app.workflows.graph import validate_next

    with pytest.raises(ValueError):
        validate_next(
            "insights",
            {
                "completed_agents": ["inventory"],
                "execution_plan": ["inventory", "forecasting", "insights"],
            },
        )


def test_queued_local_run_already_reports_its_actual_provider_mode(db, monkeypatch):
    from backend.app.models.entities import AgentRun
    from backend.app.workflows.graph import create_run

    monkeypatch.setattr(settings, "llm_provider", "ollama")
    monkeypatch.setattr(settings, "agent_mode", "live")
    identifier = create_run(db, "Show low-stock products")
    run = db.get(AgentRun, identifier)
    assert run.mode == "live" and run.status == "queued"
    assert run.state["llm_provider"] == "ollama"
    assert run.state["llm_model"] == settings.ollama_model
