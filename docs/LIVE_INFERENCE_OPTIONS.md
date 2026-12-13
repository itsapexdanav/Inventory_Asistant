# Live inference investigation and free options

Checked 2026-12-13. This documents observed results and a proposed change, not an already completed provider migration. No API key values, project secrets or provider error bodies are saved here. Billing was not enabled, and the active application remains unchanged in labelled fallback mode.

## What the Gemini checks establish

| Check | Observed result | Meaning |
|---|---|---|
| Root environment | Key present; `GEMINI_MODEL=gemini-3.5-flash-lite`; `AGENT_MODE=fallback`; LangSmith enabled | Existing configuration preserved |
| Installed SDKs | google-genai 3.9.0, langchain-google-genai 4.6.0, langchain-core 1.9.4, LangGraph 1.3.3 | Inspected actual installed interfaces; no blind upgrade |
| Provider construction | Explicit `vertexai=False`; no active Vertex environment flag | Requests use the Gemini Developer API, not accidental Vertex authentication |
| Model discovery | Succeeds; configured model and comparison model are listed | The key can reach the service; listing a model does not grant inference access |
| Direct REST, configured model | 403 PERMISSION_DENIED; free tier unavailable; billing requested | Reproduced without LangChain/LangGraph |
| Direct REST, gemini-2.5-flash comparison | Same project free-tier denial | Not fixed by selecting the older model; it is a comparison probe, not a new recommendation |
| Error categories | No invalid-key, missing-model, quota-exhaustion or verification-required indication | Evidence points to project/account eligibility rather than app code or rate limits |
| Alternate cloud credentials | None configured locally | Another cloud provider cannot be tested without a user-supplied key |

The previous direct SDK and LangChain checks also returned the same denial. We cannot inspect private Google Cloud IAM/billing or the signed-in AI Studio project console using this API key alone. We therefore cannot assert the underlying account eligibility reason or promise that creating another project will solve it.

Google's [project troubleshooting guide](https://aistudio.google.com/docs/troubleshooting#free-tier-unavailable) explicitly says that free-tier eligibility is evaluated at project level and another key in the same restricted project will not resolve it. It distinguishes this from [mobile verification requirements](https://aistudio.google.com/docs/verification). A verification prompt is only relevant if your own console actually requests verification. [India is a supported region](https://aistudio.google.com/docs/available-regions), but a supported country does not guarantee project eligibility. Quotas are [per project, not per key](https://aistudio.google.com/docs/rate-limits).

## Option A: retain Gemini with a legitimately eligible project

This preserves the current implementation and requires no provider migration.

1. Open [AI Studio Projects](https://aistudio.google.com/projects) in your own browser.
2. Identify the project associated with the existing key and inspect its status and free-tier limits. Do not enable billing.
3. If the UI explicitly says Verification needed, follow its mobile verification steps using an account with the appropriate project role.
4. If you already have another legitimately eligible, active free-tier project, obtain a key for that project and replace GEMINI_API_KEY locally in root `.env`. Do not paste it into chat.
5. Re-run one minimal inference probe before selecting live mode. Another key in the same restricted project is not a solution; another project's eligibility is not guaranteed.

No project creation, account changes, quota circumvention or billing activation was performed by the agent. Private console checks require the user.

## Option B: Groq free plan (cloud alternative)

A concrete candidate is `openai/gpt-oss-20b`, subject to the user's account eligibility and current limits. Groq documents [local tool calling](https://console.groq.com/docs/tool-use/overview) and [strict structured outputs](https://console.groq.com/docs/structured-outputs) for it. The supervisor's routing request and a specialist's tool-selection request are separate calls, so they need not combine structured-output mode and tools in one request.

The current [free-plan limits table](https://console.groq.com/docs/rate-limits) lists 30 RPM, 1,000 RPD, 8,000 TPM and 200,000 TPD for this model. Exact account limits must be checked in the user's console; availability and quotas can change. A workflow uses several model requests, not one.

Required user action: approve this provider addition, use a free-plan Groq account, and add its API key locally. No card, paid-plan upgrade or billing activation is part of the proposed work. There is no Groq key configured at present, so successful inference has not been claimed.

Implementation scope after approval:

- Add a small `ChatGroq` adapter and a provider factory; preserve Gemini as a selectable option.
- Honor a validated LLM_PROVIDER value instead of directly constructing Gemini everywhere. Keep all credentials server-side.
- Reuse RouteDecision validation, specialist prompts, tool allowlists, graph edges, shared state and approval gates.
- Compact model context into bounded, grounded summaries while keeping full actual tool outputs in persisted shared state. The current full inventory/forecast payload can be too large for a free plan's token budget.
- Add provider/model-aware configuration and connection status without changing the frontend's visual design.
- Preserve strict live failure, automatic labelled recovery, explicit fallback and LangSmith callbacks.
- Pin the new dependency and run test doubles, actual inference/tool calls, all six roles, distinct paths, shared forecast reuse, remote model/tool traces and browser checks.

No adapter or provider switch has been implemented before approval.

## Option C: existing local Ollama model

Ollama is already installed and running. The machine reports 16 GB RAM. Installed models include `qwen3:4b-instruct-2507-q4_K_M` (about 2.5 GB on disk), Qwen 2.5 3B, and several Llama/Gemma variants. No model was downloaded.

The installed Qwen 3 model reports tool/completion/thinking capabilities. Ollama documents [tool calling](https://docs.ollama.com/capabilities/tool-calling) and [JSON schema outputs](https://docs.ollama.com/capabilities/structured-outputs). Local inference does not need an external API key or cloud inference credits, and can support a network-independent exam demonstration. Hardware speed and model reliability still have to be measured.

An initial isolated structured-JSON cold probe timed out after 60 seconds. It did not reach the subsequent tool-call probe. This is not evidence of working application routing. A bounded non-thinking follow-up JSON probe passed in 15.52 seconds and selected the inventory specialist. The non-thinking tool-call probe also passed in 2.86 seconds and returned an actual `get_low_stock_products` function call. Neither probe executed an application workflow or changed the provider. The app has not been switched to Ollama.

After approval, an adapter would need validated routing, real tool-message support, sensible context/token/timeout limits, separate local live status and LangSmith model-call instrumentation. A local LLM is genuine live inference; deterministic fallback is not. Passing two small probes alone would still not prove the complete six-agent workflow.

## Option D: OpenRouter free-only models

OpenRouter documents `:free` variants and the [free-only router](https://openrouter.ai/docs/guides/routing/model-variants/free). Models must advertise tool/structured-output support; that cannot be assumed for every free model. Free availability can change.

The current [free usage policy](https://openrouter.ai/docs/api_reference/limits) generally gives accounts with no qualifying credit purchase 20 RPM and 50 requests per day. That can be restrictive for repeated multi-agent rehearsals. Do not purchase credits to raise a limit without deciding that separately.

If approved, configure only explicitly free models and no paid fallback model, inspect the model's supported parameters and data policy, add a server-only key, and verify actual calls. OpenRouter warns that a fallback to a paid model is billed at that model's price. No OpenRouter account, key or request was used here.

## Recommended decision

First check whether an existing legitimate Gemini project has free inference access, since that preserves the exact current provider. If it does not, Groq's documented tool/structured-output free model is a practical cloud candidate, while existing Ollama is an attractive local option only after its performance/tool probes pass. OpenRouter is a secondary free-only option with a tighter rehearsal budget.

Approval is needed before adding/switching an alternative application provider because that changes the agreed Gemini architecture and model/data destination. No paid billing is requested. The proposed adapter preserves inventory, forecasting, LangGraph, LangSmith, frontend design, fallback and human oversight.

## What counts as completion after inference is available

Successful minimal inference is only the start. Run inventory, forecasting, purchasing and dataset-validation objectives in strict live mode. Verify all six role events, different selected paths, actual specialist tool calls, shared numerical results, pending human review, and remote LangSmith model-call spans plus tools. Confirm each frontend run shows its actual mode/provider rather than interpreting a configured key as verified connectivity.

Until that succeeds, keep the claim narrow: business functionality and fallback graph/tool traces work; live supervisor intelligence is not yet verified.

## Approved outcome

The user selected existing local Qwen. The Ollama provider is implemented, Gemini and fallback are preserved, and four strict-live workflows covering all six roles have passed with actual LangSmith model/tool traces. See ollama_live_verification.json and PROJECT_WALKTHROUGH.md. The earlier investigation results remain historical evidence; no cloud billing was enabled.
