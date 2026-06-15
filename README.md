# 🗺️ LocalEdge

**Local Competitive Analysis Tool** — Analyze a place's competitive landscape from Google reviews with AI-powered insights.

## 📸 Screenshots

*Example: analyzing **Roscioli Salumeria con Cucina** in Rome.*

![LocalEdge — search, map and competitor selection](docs/screenshots/01-overview.png)

![LocalEdge — AI competitive analysis report](docs/screenshots/02-analysis-report.png)

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🔍 **Place Search** | Google Places Autocomplete with business detection |
| 📍 **Radius Analysis** | Find competitors within configurable radius (100m - 5km) |
| 🗺️ **Interactive Map** | Visual radius circle and competitor markers with info popups |
| ✅ **Competitor Selection** | Include/exclude specific competitors — exclusions are honoured server-side in `/api/analyze` |
| ⭐ **Review Mining** | Up to 30 reviews with diverse ratings for the target (Outscraper); Google reviews for competitors |
| 🏷️ **Topic Classification** | Trilingual (EN/IT/DE) analysis with phrase matching & negation handling |
| 📊 **Zone Summary** | Aggregate stats (avg rating, price level, competitor count) plus service/dietary mix |
| 🌊 **Blue Ocean Detection** | Identify underserved market opportunities |
| 🤝 **Service & Dietary Opportunities** | Active: takeout / delivery / dine-in / reservable / vegetarian gaps vs the zone |
| 🤖 **AI Reports** | Provider-agnostic strategic recommendations with Priority Action Tables — model & provider attributed in the response |
| ⚡ **Resilient Fetching** | Concurrent competitor lookups, retry/backoff on 429/5xx, in-memory TTL cache for Place Details/search |
| 📦 **Docker** | One-command local stack via `docker-compose` (see [DEPLOYMENT.md](DEPLOYMENT.md)) |

### 🆕 Latest Updates (v1.2)

- **Provider-agnostic AI**: report generation now routes through a multi-model chain (OpenRouter → Gemini), no longer tied to Gemini alone. The response reports which `ai_model` / `ai_provider` produced it.
- **Service / Dietary Opportunities active**: the `takeout`, `delivery`, `dineIn`, `reservable` and `servesVegetarianFood` fields are now in the Place Details field mask, so these opportunities are computed from real data.
- **Competitor exclusion applied**: `excluded_place_ids` sent from the UI are now actually dropped from the analysis.
- **German reviews**: topic classification and report language now cover German alongside English and Italian.
- **Faster & cheaper**: competitor Place Details are fetched in parallel, Outscraper is reserved for the target place only, and an in-memory TTL cache avoids re-paying for the same place. Transient 429/5xx responses are retried with exponential backoff.

> See [`CHANGELOG.md`](CHANGELOG.md) for the full history.

## 🏗️ Architecture

```
LocalEdge/
├── frontend/              # Next.js 16 + React + Tailwind CSS
│   ├── src/app/           # App Router pages
│   ├── src/components/    # UI components
│   └── src/lib/           # API client
├── backend/               # FastAPI (Python 3.10+)
│   ├── main.py            # API endpoints
│   ├── services/          # Business logic
│   │   ├── google_places.py     # Places API integration (search + details)
│   │   ├── outscraper_reviews.py # Extended reviews (30+, target only)
│   │   ├── analysis.py          # Topic classification & blue-ocean detection
│   │   ├── llm.py               # Provider-agnostic LLM gateway (OpenRouter -> Gemini)
│   │   ├── ai_report.py         # AI report builder (uses the LLM gateway)
│   │   ├── http_util.py         # Shared retry/backoff helper
│   │   └── cache.py             # In-memory TTL cache
│   └── config/            # API keys & LLM routing configuration
├── directives/            # Documentation & SOPs
└── execution/             # Utility scripts
```

## 🚀 Quick Start

### Prerequisites

- **Node.js** 18+ ([download](https://nodejs.org/))
- **Python** 3.10+ ([download](https://www.python.org/downloads/))
- **API Keys** (see below)

### Step 1: Clone & Enter Directory

```bash
git clone https://github.com/DaMa02/LocalEdge---A-Local-Competitive-Analysis-Tool.git
cd LocalEdge---A-Local-Competitive-Analysis-Tool
```

### Step 2: Configure API Keys

| API | Purpose | Required? | Get It |
|-----|---------|-----------|--------|
| **OpenRouter** | AI report generation (primary LLM, multi-model routing) | **Required for AI reports** | [OpenRouter Keys](https://openrouter.ai/keys) |
| **Google Maps** | Maps, Places Autocomplete, nearby search, reviews, geocoding | **Required** | [Google Cloud Console](https://console.cloud.google.com/apis/credentials) |
| **Gemini** *(optional)* | Last-resort LLM fallback if the OpenRouter chain fails | Optional | [Google AI Studio](https://aistudio.google.com/apikey) |
| **Outscraper** *(optional)* | 30+ reviews for the target place | Optional | [Outscraper Dashboard](https://outscraper.com/) |

> The AI report is produced by the **OpenRouter** chain by default; Google's key is used **only** for Maps/Places (it does not generate reports). See [AI Provider (OpenRouter)](#-ai-provider-openrouter) below.

#### Backend Keys

```bash
# Copy template
cp backend/config/keys.example.toml backend/config/keys.toml

# Edit with your keys
nano backend/config/keys.toml   # or use any editor
```

**backend/config/keys.toml:**
```toml
[google]
maps_api_key = ""        # Required: Maps / Places / reviews

[openrouter]
api_key = ""             # Required for AI reports (primary LLM)

[gemini]
api_key = ""             # Optional: last-resort LLM fallback

[outscraper]
api_key = ""             # Optional: 30+ reviews for the target place
```

Every key can also be provided as an environment variable instead of the TOML file
(`GOOGLE_MAPS_API_KEY`, `OPENROUTER_API_KEY`, `GEMINI_API_KEY`, `OUTSCRAPER_API_KEY`).
Environment variables take precedence, which is handy for Docker, CI or a hosted deploy.

#### Frontend Keys

```bash
# Copy template
cp frontend/env.example frontend/.env.local

# Edit with your Google Maps key
nano frontend/.env.local
```

**frontend/.env.local:**
```
NEXT_PUBLIC_GOOGLE_MAPS_API_KEY=
NEXT_PUBLIC_API_URL=http://localhost:8000
```

> ⚠️ **Security**: Both `keys.toml` and `.env.local` are gitignored. Never commit API keys!

### Step 3: Start Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start server
uvicorn main:app --reload --port 8000
```

Backend runs at: **http://localhost:8000**

### Step 4: Start Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

Frontend runs at: **http://localhost:3000**

### Step 5: Use the App

1. Open http://localhost:3000
2. Search for a restaurant, bar, or cafe
3. Adjust radius slider (100m - 5km) — map shows radius circle
4. **Optionally**: Click "Edit Selection" to exclude specific competitors
5. Click **"Analyze this place"**
6. View AI-generated competitive report with priority actions

## 🤖 AI Provider (OpenRouter)

Report generation is **provider-agnostic**. The backend routes each prompt through an
ordered chain of `(provider, model)` targets and returns the output of the first one
that succeeds, falling back to the next target on rate-limits or transient errors.

**Default chain** (cheap, high-value, vendor-diverse for resilience):

| Order | Provider | Model | Role |
|-------|----------|-------|------|
| 1 | OpenRouter | `deepseek/deepseek-v4-flash` | Primary — best value |
| 2 | OpenRouter | `qwen/qwen3-235b-a22b-2507` | Secondary |
| 3 | OpenRouter | `google/gemma-3-27b-it` | Open-weight backup |
| 4 | Gemini | `gemini-2.0-flash` | Last-resort safety net (needs a Gemini key) |

A single **OpenRouter** key covers the first three targets — OpenRouter exposes dozens of
models (DeepSeek, Qwen, Gemma, GPT, Claude, Llama, ...) behind one OpenAI-compatible
endpoint. The Gemini fallback is optional and only used if the whole OpenRouter chain fails.

> Google's Maps/Places key is **never** used for report generation — Google here is strictly Maps/Places.

### Configuring the chain

Define the chain explicitly in `backend/config/keys.toml` with an array of `[[llm.route]]`
tables (first is primary):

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

Or override just the primary target with environment variables (the configured
fallbacks are preserved):

```bash
export LLM_PROVIDER=openrouter
export LLM_MODEL=qwen/qwen3-235b-a22b-2507
# Optional tuning:
export LLM_TEMPERATURE=0.4
export LLM_MAX_OUTPUT_TOKENS=1800
```

For the full SOP (adding/swapping models, cost notes, fallback behaviour) see
[`directives/llm_providers.md`](directives/llm_providers.md).

## 📡 API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check |
| `GET` | `/api/search_places?lat=...&lng=...&radius=...&type=...` | Find nearby competitors |
| `POST` | `/api/analyze` | Full competitive analysis with AI report |

### Example: Analyze Request

```bash
curl -X POST http://localhost:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "lat": 40.8477,
    "lng": 14.2575,
    "radius": 800,
    "type": "restaurant",
    "target_place_id": "ChIJebC2jT8IOxMRQrZlcy2Xslo",
    "excluded_place_ids": []
  }'
```

The response includes `ai_model` and `ai_provider` so the UI can attribute which model
wrote the report. See [`directives/api_contract.md`](directives/api_contract.md) for the
full schema.

## ⚙️ Configuration

### Google Cloud Setup

Enable these APIs in [Google Cloud Console](https://console.cloud.google.com/apis/library):

- ✅ Maps JavaScript API
- ✅ Places API (New)

### Review Limits

| Source | Reviews/Place | Cost |
|--------|---------------|------|
| Google Places API | 5 (max) | Included |
| Outscraper (optional) | 30+ | 500 free/month, then $3/1000 |

Outscraper is used **only for the target place** to preserve the free quota; competitors
always use Google's reviews. Without an Outscraper key the target also falls back to
Google's 5-review limit (still functional, but less comprehensive analysis).

## 🐳 Docker

Run the full stack (backend + frontend) without installing Node/Python toolchains locally:

```bash
docker compose up --build
```

Pass your keys as environment variables (no `keys.toml` needed inside the container) — see
[DEPLOYMENT.md](DEPLOYMENT.md) for the compose file, environment variables, and production notes.

## 🧪 Testing

```bash
# Activate backend venv
cd backend && source venv/bin/activate

# Run smoke test
cd ../execution
python smoke_test.py
```

For unit tests, install the dev dependencies and run pytest:

```bash
cd backend && source venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

## 📁 Project Structure

| Directory | Purpose |
|-----------|---------|
| `frontend/` | Next.js React application |
| `backend/` | FastAPI Python server |
| `directives/` | Documentation and SOPs |
| `execution/` | Utility scripts (smoke test) |
| `.tmp/` | Temporary files (gitignored) |

## 🔧 Troubleshooting

### "API key not valid" Error
- Verify keys in `backend/config/keys.toml` and `frontend/.env.local`
- Ensure APIs are enabled in Google Cloud Console
- Check API key restrictions (HTTP referrers, IP addresses)

### "Report Generation Unavailable"
- Set an `OPENROUTER_API_KEY` (or `[openrouter].api_key`) — it is the primary report provider
- If you rely on the Gemini fallback only, make sure `GEMINI_API_KEY` is set
- The structured analysis still renders even when no LLM responds

### "Cannot connect to localhost:8000"
- Ensure backend is running (`uvicorn main:app --reload --port 8000`)
- Check no other service uses port 8000

### "0 reviews" displayed
- This is normal without an Outscraper API key
- Google Places API returns max 5 reviews
- Add an Outscraper key for 30+ reviews with diverse ratings on the target

### Map not showing competitors
- Make sure to wait for auto-search to complete (after selecting a business)
- Check that the radius is large enough to include nearby places

## 📄 License

MIT License - feel free to use, modify, and distribute.

---

**Built with** Next.js • FastAPI • Google Places API • OpenRouter • Gemini
