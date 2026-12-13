# Inventory Assistant development instructions

Read PROJECT_PLAN.md, DEVELOPMENT_LOG.md and recent Git history before continuing.
Preserve user work. Never reset history or push without explicit permission.
Implement one numbered activity at a time; verify, update tracking, then commit.
Use the eight milestones and activity numbers in PROJECT_PLAN.md.
Keep React/TypeScript, FastAPI/SQLAlchemy and LangGraph layers separate.
Exactly six primary application agents: supervisor, data, inventory, forecasting,
restocking, insights. Live mode uses the configured Groq, Gemini or approved local Ollama/Qwen provider for routing and allowlisted tool calls;
fallback must be visibly labelled. Tools own all business calculations.
Never record hidden reasoning, secrets or invented evidence. Root .env is ignored.
Use chronological forecast validation; do not use future actuals as lag features.
CSV imports require preview and confirmation. Recommendations require approval;
approval only saves a local draft and never contacts suppliers.
Archive products to preserve sales and audit history. No silent seed resets.
Keep LangSmith optional and document that traces can contain queries/tool data.
Run meaningful tests and maintain honest known limitations. Do not write the final
academic report. Capture screenshots only from the running application.
