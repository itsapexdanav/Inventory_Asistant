from typing import TypedDict


class WorkflowState(TypedDict):
    run_id: str
    session_id: str | None
    conversation_history: list[dict]
    user_query: str
    product_id: int | None
    horizon: int
    llm_provider: str
    llm_model: str
    mode: str
    execution_plan: list[str]
    completed_agents: list[str]
    current_agent: str
    tool_results: dict
    warnings: list[str]
    errors: list[str]
    iteration_count: int
    retry_count: int
    approval_status: str
    final_response: str
