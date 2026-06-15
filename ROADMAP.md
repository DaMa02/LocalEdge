# 🛣️ Roadmap

Concrete ideas for future LocalEdge work. Not commitments — a backlog to pull from.
Roughly ordered from quick wins to larger efforts.

## Near-term

- **Disk-backed cache** — persist the Place Details / search cache (SQLite or a JSON file
  on disk) so it survives restarts and cuts Google billing across sessions, not just within
  one process. Builds on `backend/services/cache.py` (currently in-memory, per-process).
- **CSV / JSON export** — export the analysis (zone summary, topic gaps, sample reviews,
  blue-ocean opportunities) as a downloadable CSV/JSON from the UI, for spreadsheets and
  sharing.
- **More place types** — extend beyond `restaurant` / `bar` / `cafe` to bakeries, gyms,
  hair salons, hotels, etc. Mostly a matter of `includedTypes` plus type-specific topic
  lexicons in `analysis.py`.
- **LLM cost & latency telemetry** — log which routing target answered, token usage, and
  latency per request; surface a small "powered by `ai_provider`/`ai_model`" line and a
  rolling cost estimate.

## Mid-term

- **Per-aspect sentiment** — replace the lexicon topic tagger with per-aspect sentiment
  (positive/negative score per topic) instead of borrowing the star rating, for sharper
  topic gaps. Consider a small local model or an LLM pass for low-confidence reviews.
- **i18n UI** — localize the frontend (EN/IT/DE to match the review languages already
  supported) with a language switcher; the backend report already adapts to review language.
- **Historical tracking** — store analyses over time per place so users can see how rating,
  topic gaps and opportunities shift; show trend lines.
- **More review languages** — extend the topic lexicon beyond EN/IT/DE (ES, FR, PT) and let
  the report follow suit.

## Larger efforts

- **Auth & multi-user** — accounts, saved analyses, per-user API keys / usage limits, and a
  history dashboard. Enables a hosted multi-tenant deployment.
- **End-to-end tests** — Playwright e2e covering search → select → analyze → report, plus
  backend integration tests (mock Google/OpenRouter via `respx`) wired into CI.
- **Streaming AI reports** — stream the report token-by-token to the UI (SSE/WebSocket) so
  users see output as it generates instead of waiting for the full response.
- **Configurable analysis weights** — let users tune topic-gap thresholds, blue-ocean
  strength tiers, and review sampling from the UI instead of hard-coded constants.
