# LLM Providers and Routing

This directive documents the provider-agnostic LLM gateway used for AI report
generation in LocalEdge: which providers are supported, how the routing chain is
built, how to add or swap a model, where the keys live, and how fallback/retry
behaves.

The gateway lives in `backend/services/llm.py`; routing configuration is resolved
in `backend/config/__init__.py`. Report generation calls it through
`backend/services/ai_report.py`.

> **Scope:** this is for *report generation* only. Google Maps / Places (geocoding,
> nearby search, reviews) is a separate integration with its own key and never goes
> through this gateway. See `directives/google_limits.md`.

---

## Supported Providers

| Provider | Backend | Endpoint | Key |
|----------|---------|----------|-----|
| `openrouter` | OpenAI-compatible chat completions | `https://openrouter.ai/api/v1/chat/completions` | `OPENROUTER_API_KEY` / `[openrouter].api_key` |
| `gemini` | Google Generative Language REST | `https://generativelanguage.googleapis.com/v1beta` | `GEMINI_API_KEY` / `[gemini].api_key` |

OpenRouter is the default primary: a single key exposes dozens of models
(DeepSeek, Qwen, Gemma, GPT, Claude, Llama, ...) behind one OpenAI-compatible
endpoint. Gemini is the default last-resort fallback and uses Google's own REST API.

To add a new provider, implement an `async` backend function with the same signature
as `_call_openrouter` / `_call_gemini` in `llm.py` and register it in the `_BACKENDS`
dict (`{"<provider>": <function>}`).

---

## How the Chain Is Built

The gateway tries an ordered list of `(provider, model)` targets and returns the first
one that produces a non-empty response. A target is only abandoned on error
(rate-limit, transient server error, empty/invalid response). `LLMError` is raised only
when **every** target fails.

The chain is resolved in `_resolve_route()` with this precedence:

1. **`[[llm.route]]`** array of tables in `keys.toml` (first entry = primary).
2. **Legacy flat keys**: `provider`/`model` (+ optional `fallback_provider`/`fallback_model`).
3. **Built-in default chain** (below).

If both `LLM_PROVIDER` and `LLM_MODEL` env vars are set, that target is forced to the
front of the resolved chain (de-duplicated), so a single env var can override the
primary without losing the configured fallbacks.

### Default chain

| Order | Provider | Model |
|-------|----------|-------|
| 1 | `openrouter` | `deepseek/deepseek-v4-flash` |
| 2 | `openrouter` | `qwen/qwen3-235b-a22b-2507` |
| 3 | `openrouter` | `google/gemma-3-27b-it` |
| 4 | `gemini` | `gemini-2.0-flash` |

Defined as `_DEFAULT_ROUTE` in `backend/config/__init__.py`.

---

## How to Add or Change a Model

### Option A — config file (recommended)

Edit `backend/config/keys.toml`:

```toml
[llm]
temperature = 0.4
max_output_tokens = 1800

[[llm.route]]
provider = "openrouter"
model = "deepseek/deepseek-v4-flash"

[[llm.route]]
provider = "openrouter"
model = "qwen/qwen3-235b-a22b-2507"

[[llm.route]]
provider = "openrouter"
model = "google/gemma-3-27b-it"

[[llm.route]]
provider = "gemini"
model = "gemini-2.0-flash"
```

Reorder, add or remove `[[llm.route]]` entries to change priority. The first entry is
the primary; the rest are fallbacks in order.

### Option B — environment variables

Override just the primary target (fallbacks from the config/default chain are kept):

```bash
export LLM_PROVIDER=openrouter
export LLM_MODEL=qwen/qwen3-235b-a22b-2507
export LLM_TEMPERATURE=0.4
export LLM_MAX_OUTPUT_TOKENS=1800
```

Use this for quick experiments or per-deploy overrides (Docker, CI) without editing files.

> Model IDs must match the provider's catalogue exactly: OpenRouter uses
> `vendor/model` slugs (e.g. `deepseek/deepseek-v4-flash`); Gemini uses bare model names
> (e.g. `gemini-2.0-flash`). A wrong ID just makes that target fail and the chain moves on.

---

## Where the Keys Live

Keys are read by `_from_env_or_toml()` in `config/__init__.py`. **Environment variables
take precedence** over `keys.toml`, so the app can run without a secrets file on disk
(Docker, CI, hosted deploy).

| Purpose | Env var | TOML |
|---------|---------|------|
| OpenRouter (primary LLM) | `OPENROUTER_API_KEY` | `[openrouter].api_key` |
| Gemini (LLM fallback) | `GEMINI_API_KEY` | `[gemini].api_key` |
| Google Maps / Places | `GOOGLE_MAPS_API_KEY` | `[google].maps_api_key` |
| Outscraper (reviews) | `OUTSCRAPER_API_KEY` | `[outscraper].api_key` |

`keys.toml` is gitignored. Never commit real keys; `keys.example.toml` ships with empty
placeholders only.

---

## Cost Notes

The default chain favours cheap, high-value models and only escalates if they fail.

- **DeepSeek / Qwen (via OpenRouter)** — Chinese best-value models. Very low cost per
  million tokens relative to frontier US models, with quality that is more than adequate
  for the structured, grounded report this app produces. These carry the primary load.
- **`google/gemma-3-27b-it` (via OpenRouter)** — open-weight 27B instruct model; cheap
  and a good vendor-diverse backup if the first two are unavailable.
- **`gemini-2.0-flash` (direct Gemini)** — last-resort safety net. Only reached if the
  whole OpenRouter chain fails; requires a Gemini key. Flash tier keeps it cheap/fast.

Cost controls already in place:
- Report prompts cap reviews (8 in the payload) and `max_output_tokens` (default 1800).
- `temperature` defaults to 0.4 for stable, concise output.
- Cheapest model is primary; expensive paths are only fallbacks.

---

## Fallback and Retry Behaviour

Two independent layers:

1. **Per-request retry** (`services/http_util.py`, `request_with_retry`): each HTTP call
   retries with exponential backoff (1s, 2s, 4s, ...) on `429, 500, 502, 503, 504`, up to
   3 attempts, before giving up on that target.
2. **Chain fallback** (`llm.py`, `generate`): if a target ultimately fails (after its
   retries) or returns an empty/invalid response, the gateway records the error and moves
   to the next target in the chain.

If every target fails, `generate()` raises `LLMError`. `ai_report.generate_report()`
catches it and returns a friendly "Report Generation Unavailable" Markdown message with
`model`/`provider` set to `"none"`, so the rest of the analysis still renders.

The provider and model that actually answered are returned to the caller and surfaced in
the `/api/analyze` response as `ai_provider` / `ai_model`.

---

## Known Issues / Notes

1. **Empty responses count as failures** — a target that returns blank text triggers
   fallback to the next target (treated like an error).
2. **Provider/model mismatch is silent at config time** — an invalid model ID isn't
   validated up front; it simply makes that target fail at request time.
3. **No streaming yet** — the gateway returns the full text in one call. Streaming is on
   the roadmap (`ROADMAP.md`).
4. **OpenRouter app attribution** — requests send `HTTP-Referer` and `X-Title` headers
   identifying LocalEdge, as OpenRouter recommends for usage attribution.
