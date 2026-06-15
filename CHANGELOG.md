# Changelog

All notable changes to LocalEdge are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## v1.2 - 2026-06-15

### Added
- **Provider-agnostic LLM gateway** (`backend/services/llm.py`): routes report
  generation through an ordered chain of `(provider, model)` targets and returns
  the first success. Default chain: `deepseek/deepseek-v4-flash`,
  `qwen/qwen3-235b-a22b-2507`, `google/gemma-3-27b-it` (all via OpenRouter), then
  `gemini-2.0-flash` as a last-resort safety net.
- **OpenRouter provider** as the default primary LLM (OpenAI-compatible endpoint,
  one key for many models).
- **LLM routing configuration** in `backend/config/__init__.py`: `[llm]` section with
  an `[[llm.route]]` array (provider/model) plus `temperature` and
  `max_output_tokens`. `LLM_PROVIDER`/`LLM_MODEL` env vars force the primary target
  while preserving configured fallbacks.
- **German (DE) support** in review topic classification and AI report language,
  alongside English and Italian.
- **`ai_model` and `ai_provider`** fields in the `/api/analyze` response so the UI can
  attribute which model produced the report.
- **In-memory TTL cache** (`backend/services/cache.py`) for Place Details and nearby
  search results to avoid re-paying for the same place within a session.
- **Shared retry/backoff helper** (`backend/services/http_util.py`) with exponential
  backoff on 429/5xx, used by both the LLM gateway and the Google Places integration.
- **`requirements-dev.txt`** with `pytest`, `pytest-asyncio` and `respx` for testing.

### Fixed
- **Service / Dietary Opportunities now work**: `takeout`, `delivery`, `dineIn`,
  `reservable` and `servesVegetarianFood` are now included in the Place Details field
  mask, so the zone service mix and blue-ocean detection have real data.
- **Competitor exclusion is applied**: `excluded_place_ids` sent from the UI are now
  actually dropped from the analysis in `/api/analyze`.

### Changed
- **Report generation is provider-agnostic** — no longer hard-wired to Gemini. Google's
  key is now used **only** for Maps/Places (geocoding, nearby search, reviews).
- **Outscraper reserved for the target place** only; competitors use Google's reviews,
  saving Outscraper quota.
- **Competitor Place Details fetched in parallel** (bounded concurrency) for speed.

## v1.1

### Added
- **Map Visualization**: blue radius circle for the analysis area; red markers for competitors.
- **Competitor Selector**: toggle competitors on/off before running analysis.
- **Enhanced AI Reports**: cleaner formatting with emoji headers, bold insights, and structured tables.

### Changed
- **Smart Data Filtering**: empty topics (0 reviews) are hidden; natural language for price levels.
- **Improved Topic Analysis**: phrase-based scoring, negation handling, confidence levels.

## v1.0

### Added
- Initial release: Google Places search, radius analysis, bilingual (EN/IT) topic
  classification, zone summary, blue-ocean detection, and Gemini-powered AI reports.
