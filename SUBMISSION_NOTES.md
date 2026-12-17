# Submission verification

Verification performed in the supplied project snapshot:

- Automated tests: **76 passed** (`python -m pytest -q`).
- JSON Schema validation: all four required result files validate against `schema/result.schema.json`.
- Case A: `partial`, 2 independently validated distinct routes.
- Case B: `partial`, 1 independently validated route.
- Case B clearance preference: `partial`, 1 independently validated route; preference persisted in the same session.
- Case C: `infeasible`, with a complete-barrier proof.

The A and B runs did not produce the requested maximum of three routes. The outputs deliberately report `partial` with `budget_exhausted` rather than inventing additional routes or misreporting success. Case B and B-clearance were executed through the same `session.json`, preserving the earlier constraints and changing the requested obstacle set, altitude cap and ranking preference.

Use `LLM_PROVIDER=mock` for offline reproduction. The mock provider is a stub for repeatable tests and demonstrations; use a configured OpenAI-compatible model or Ollama model for live LLM interpretation/tool-selection evaluation.
