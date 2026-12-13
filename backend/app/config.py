"""Root-relative configuration, independent of the process working directory."""

import os
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
    app_name: str = "Inventory Assistant"
    app_env: str = "development"
    serve_frontend: bool = False

    database_url: str = "sqlite:///./inventory.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    llm_provider: Literal["groq", "gemini", "ollama"] = "groq"
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-20b"
    groq_max_tokens: int = Field(default=512, ge=128, le=2048)
    groq_max_calls_per_workflow: int = Field(default=12, ge=1, le=30)
    groq_request_interval_seconds: float = Field(default=10, ge=1, le=60)
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3:4b-instruct-2507-q4_K_M"
    ollama_num_ctx: int = Field(default=8192, ge=2048, le=32768)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    agent_mode: Literal["auto", "live", "fallback"] = "auto"
    max_agent_steps: int = Field(default=20, ge=2, le=50)
    max_agent_retries: int = Field(default=2, ge=0, le=3)
    llm_timeout_seconds: int = Field(default=60, ge=1, le=120)
    langsmith_tracing: bool = False
    langsmith_api_key: str = ""
    langsmith_project: str = "inventory-assistant"
    langsmith_endpoint: str = "https://api.smith.langchain.com"
    langsmith_workspace_id: str = ""
    langsmith_agent_id: str = ""
    langsmith_agent_environment: str = ""
    app_access_token: str = ""

    @property
    def execution_mode(self) -> str:
        return (
            "live"
            if self.agent_mode == "live" or (self.agent_mode == "auto" and self.provider_configured)
            else "fallback"
        )

    @property
    def llm_model(self) -> str:
        return {"groq": self.groq_model, "ollama": self.ollama_model, "gemini": self.gemini_model}[
            self.llm_provider
        ]

    @property
    def provider_configured(self) -> bool:
        if self.llm_provider == "groq":
            return bool(self.groq_api_key and self.groq_model)
        if self.llm_provider == "ollama":
            return bool(self.ollama_model and self.ollama_base_url)
        return bool(self.gemini_api_key)

    @property
    def resolved_database_url(self) -> str:
        if self.database_url.startswith("sqlite:///./"):
            return "sqlite:///" + (ROOT / self.database_url.removeprefix("sqlite:///./")).as_posix()
        return self.database_url.replace("postgres://", "postgresql+psycopg://", 1).replace(
            "postgresql://", "postgresql+psycopg://", 1
        )


settings = Settings()
# LangChain reads tracing configuration from environment, not Pydantic settings.
for name in (
    "langsmith_tracing",
    "langsmith_api_key",
    "langsmith_project",
    "langsmith_endpoint",
    "langsmith_workspace_id",
    "langsmith_agent_id",
    "langsmith_agent_environment",
):
    value = getattr(settings, name)
    # An environment without an agent ID invalidates ordinary project-based tracing.
    if name.startswith("langsmith_agent_") and not settings.langsmith_agent_id:
        os.environ.pop(name.upper(), None)
        continue
    if value or name == "langsmith_tracing":
        os.environ[name.upper()] = str(value).lower() if isinstance(value, bool) else str(value)
    else:
        os.environ.pop(name.upper(), None)
