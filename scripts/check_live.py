"""Opt-in minimal live test: one model call; never prints credentials or provider errors."""

import sys

from backend.app.agents.provider import GeminiProvider
from backend.app.config import settings


def main():
    if not settings.gemini_api_key:
        print("Not tested: configure GEMINI_API_KEY in root .env, then restart/retry.")
        return 2
    try:
        result = GeminiProvider().model.invoke("Reply OK only. Connectivity test.")
    except Exception:
        print(
            "Connectivity failed. Check your local key, model, network and quota. Credentials were not printed."
        )
        return 1
    print("Gemini response received." if result.content else "Empty response received.")
    print(
        "LangSmith tracing is enabled; verify delivery in your project."
        if settings.langsmith_tracing
        else "LangSmith tracing is disabled."
    )
    return 0 if result.content else 1


if __name__ == "__main__":
    sys.exit(main())
