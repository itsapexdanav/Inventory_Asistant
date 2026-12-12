# Practical extension exercises

These exercises describe future work; they are not implemented features. Keep the initial six-agent scope unless the examiner requests a new agent.

| Exercise | Relevant existing files | Approach | How to verify |
|---|---|---|---|
| Supplier Evaluation Agent | agents/definitions.py, provider.py, workflows/graph.py, tools/registry.py, models/entities.py | Add a seventh role only for the requested extension; gather supplier delivery/cost history via a new migration; add allowlisted scoring tool and validated supervisor target/dependency. | Deterministic provider double routes supplier query only; unauthorized tools rejected; numeric score unit tests. |
| ABC classification | services/inventory.py, routes/api.py, pages/Inventory.tsx | Calculate annual consumption value with Decimal from recorded quantities and cost; sort cumulatively; label A/B/C with documented thresholds. Keep numeric classification outside LLM. | Hand-calculated fixture, ties, zero total value, archive exclusion. |
| Expiry alerts | models/entities.py, migrations/, pages/Planning.tsx | Prefer batch/lot inventory rather than one expiry per SKU; add expiry dates/remaining quantities; alerts filter on reference date. | Date boundary, null expiry, expired versus soon, no negative stock. |
| New forecast horizon | schemas.py, forecasting/evaluation.py, services/forecasting.py, provider.py, forecasting/scenario pages | Extend validated horizon enums consistently; keep recursive RF and chronological splits. | Request validation, output length, final date, no future actuals. |
| New forecast algorithm | forecasting/models.py, evaluation.py | Add an eligible predict branch or refactor to a model registry; specify sufficient-history rules; use the same validation selection and nonnegative outputs. | Baseline comparison, zero/constant/sparse series, separate test evaluation. |
| Excel export | routes/api.py export_csv, pages/Workspace.tsx | Add an explicitly approved dependency if needed; encode data cells as values rather than formulas; preserve currency precision and source references. | Read exported workbook and compare known rows, formula-injection input and empty results. |
| Budget-constrained restocking | services/restocking.py, schemas.py, pages/Restocking.tsx | Accept Decimal budget; allocate whole units by a documented priority policy and report unfulfilled quantities. Keep human approval. | Total cost never exceeds budget, zero/insufficient budget, tie priority and nonnegative units. |
| Supplier comparison | Supplier model, restocking.py, ForecastResponse, frontend planning pages | Model product/supplier offers with cost, lead time and availability. Compare total cost and expedite risk without contacting suppliers. | Fixture where cheapest is slowest; validate rationale and reference supplier offer IDs. |

For any exercise: inspect current AGENTS.md/plan/log first, preserve user data, add a migration for schema changes, keep algorithms outside prompts, update meaningful tests and evidence, document the limitation, and make a verified conventional local commit. Do not silently change the meaning of existing metrics or formulas.
