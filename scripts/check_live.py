"""Opt-in minimal live test: one model call; never prints credentials or provider errors."""

import sys

from backend.app.agents.provider import create_provider, provider_error_summary
from backend.app.config import settings


def main():
    if not settings.provider_configured:
        print("Not tested: configure the selected provider in root .env, then restart/retry.")
        return 2
    try:
        result = create_provider().model.invoke("Reply OK only. Connectivity test.")
    except Exception as error:
        print(provider_error_summary(error))
        return 1
    print(
        f"{settings.llm_provider} response received."
        if result.content
        else "Empty response received."
    )
    print(
        "LangSmith tracing is enabled; verify delivery in your project."
        if settings.langsmith_tracing
        else "LangSmith tracing is disabled."
    )
    return 0 if result.content else 1


if __name__ == "__main__":
    sys.exit(main())
