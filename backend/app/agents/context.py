"""Bounded, grounded model context. Full tool results stay in shared state/database."""


def compact(value, depth=0):
    if depth > 8:
        return {"omitted": "nested detail; full result retained in workflow state"}
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            if key in ["history", "forecast"] and isinstance(item, list):
                result[key] = {"point_count": len(item), "last_point": item[-1] if item else None}
            else:
                result[key] = compact(item, depth + 1)
        return result
    if isinstance(value, list):
        items = [compact(item, depth + 1) for item in value[:5]]
        return (
            items
            if len(value) <= 5
            else {"items": items, "total_items": len(value), "omitted_items": len(value) - 5}
        )
    if isinstance(value, str):
        return value if len(value) <= 320 else value[:320] + " [truncated for model context]"
    return value


def routing_context(state):
    return {
        key: (
            [compact(message) for message in (state.get(key) or [])[-8:]]
            if key == "conversation_history"
            else compact(state.get(key))
        )
        for key in [
            "user_query",
            "conversation_history",
            "completed_agents",
            "tool_results",
            "warnings",
            "errors",
            "product_id",
            "horizon",
            "execution_plan",
        ]
    }
