"""Offline Groq wire protocol, budget limits and strict failure verification."""

import json

import httpx
import pytest
from groq import Groq
from langchain_core.tools import tool
from sqlalchemy import select

from backend.app.agents.provider import GroqProvider, LiveModeError, create_provider
from backend.app.config import settings


@pytest.fixture
def groq_factory(monkeypatch):
    monkeypatch.setattr(settings, "llm_provider", "groq")
    monkeypatch.setattr(settings, "groq_api_key", "offline-test-key")
    monkeypatch.setattr(settings, "agent_mode", "live")
    monkeypatch.setattr(settings, "groq_max_calls_per_workflow", 12)
    monkeypatch.setattr("backend.app.agents.provider.groq_rate_limiter", lambda interval: None)

    def factory(handler):
        provider = create_provider()
        assert isinstance(provider, GroqProvider)
        provider.model.client = Groq(
            api_key="offline-test-key",
            max_retries=0,
            http_client=httpx.Client(transport=httpx.MockTransport(handler)),
        ).chat.completions
        return provider

    return factory


def completion(message, finish_reason="stop"):
    return httpx.Response(
        200,
        json={
            "id": "offline-completion",
            "object": "chat.completion",
            "created": 0,
            "model": "openai/gpt-oss-20b",
            "choices": [{"index": 0, "message": message, "finish_reason": finish_reason}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
        },
    )


def test_groq_structured_routing_and_native_tools_use_correct_wire_protocol(groq_factory):
    requests = []

    def handler(request):
        body = json.loads(request.content)
        requests.append(body)
        if "response_format" in body:
            return completion(
                {
                    "role": "assistant",
                    "content": json.dumps(
                        {
                            "next_agent": "inventory",
                            "execution_plan": ["inventory", "insights"],
                            "product_id": 2,
                            "horizon": 7,
                            "action_summary": "Inspect stock",
                        }
                    ),
                }
            )
        return completion(
            {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call-stock",
                        "type": "function",
                        "function": {"name": "stock_check", "arguments": "{}"},
                    }
                ],
            },
            "tool_calls",
        )

    provider = groq_factory(handler)
    state = {
        "user_query": "Show stock",
        "completed_agents": [],
        "execution_plan": [],
        "product_id": 2,
        "horizon": 7,
        "retry_count": 0,
    }
    decision = provider.route(state, [{"id": 2, "name": "Mouse"}])
    assert decision.execution_plan == ["inventory", "insights"]

    @tool
    def stock_check():
        """Inspect current stock without changing inventory."""
        return {"stock": 3}

    calls = provider.select_tools(
        "inventory", "Inspect stock", [stock_check], {"query": "Show stock"}
    )
    assert calls[0]["name"] == "stock_check" and calls[0]["args"] == {}
    route_schema = requests[0]["response_format"]["json_schema"]
    assert route_schema["strict"] is True
    schema = route_schema["schema"]
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == set(schema["properties"])
    assert "finish" not in schema["properties"]["next_agent"]["enum"]
    assert requests[1]["tool_choice"] == "required"
    assert requests[1]["tools"][0]["function"]["name"] == "stock_check"
    assert all(r["include_reasoning"] is False and r["max_tokens"] == 512 for r in requests)
    assert provider.model.max_retries == 0 and provider.budget.calls == 2
    assert requests[1]["tools"][0]["function"]["parameters"]["additionalProperties"] is False
    assert provider.budget.input_tokens == 20 and provider.budget.output_tokens == 10


def test_groq_budget_blocks_before_another_http_request(groq_factory):
    requests = []

    def handler(request):
        requests.append(request)
        return completion({"role": "assistant", "content": "OK"})

    provider = groq_factory(handler)
    provider.budget.limit = 1
    provider.model.invoke("One offline request")
    with pytest.raises(LiveModeError, match="call limit reached"):
        provider.model.invoke("Must never reach transport")
    assert len(requests) == 1


def test_groq_quota_failure_is_not_retried_or_silently_fallback(groq_factory, db_factory):
    from backend.app.models.entities import AgentEvent, AgentRun
    from backend.app.workflows.graph import create_run, execute_run

    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(
            429,
            json={
                "error": {
                    "message": "Quota denied: offline-sensitive-marker",
                    "type": "rate_limit_error",
                    "code": "rate_limit_exceeded",
                }
            },
        )

    provider = groq_factory(handler)
    with db_factory() as db:
        rid = create_run(db, "Show stock", product_id=1, horizon=7)
    execute_run(rid, provider_override=provider)
    with db_factory() as db:
        run = db.get(AgentRun, rid)
        events = list(db.scalars(select(AgentEvent).where(AgentEvent.run_id == rid)))
        assert run.mode == "live" and run.status == "failed"
        assert not any(event.event_type == "fallback" for event in events)
        assert "offline-sensitive-marker" not in json.dumps(run.state)
        assert "rate/quota" in json.dumps(run.state)
    assert len(requests) == 1


def test_groq_missing_key_cannot_select_another_provider(monkeypatch):
    monkeypatch.setattr(settings, "llm_provider", "groq")
    monkeypatch.setattr(settings, "groq_api_key", "")
    assert not settings.provider_configured
    with pytest.raises(LiveModeError, match="GROQ_API_KEY"):
        create_provider()


def test_groq_completed_validated_plan_closes_without_another_request(groq_factory):
    def handler(request):
        raise AssertionError("Completed-plan closure must not use inference")

    provider = groq_factory(handler)
    decision = provider.route(
        {
            "execution_plan": ["inventory", "insights"],
            "completed_agents": ["inventory", "insights"],
            "product_id": 2,
            "horizon": 7,
        },
        [],
    )
    assert decision.next_agent == "finish" and provider.budget.calls == 0
