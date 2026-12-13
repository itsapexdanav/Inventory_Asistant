"""Isolated browser-test server: unique runtime DB, no live services or user data."""

import os
import sys
from pathlib import Path
from uuid import uuid4

import uvicorn
from alembic import command
from alembic.config import Config

ROOT = Path(__file__).resolve().parents[1]
os.environ["DATABASE_URL"] = "sqlite:///" + (ROOT / "runtime" / f"e2e-{uuid4().hex}.db").as_posix()
os.environ["AGENT_MODE"] = "fallback"
os.environ["LLM_PROVIDER"] = "gemini"
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGSMITH_API_KEY"] = ""
os.environ["GEMINI_API_KEY"] = ""
os.environ["GROQ_API_KEY"] = ""
os.environ["APP_ENV"] = "test"
os.environ["APP_ACCESS_TOKEN"] = ""
os.environ["CORS_ORIGINS"] = "http://127.0.0.1:5174"
sys.path.insert(0, str(ROOT))

(ROOT / "runtime").mkdir(exist_ok=True)
command.upgrade(Config(str(ROOT / "alembic.ini")), "head")
uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8001)
