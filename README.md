# 🗺️ LocalEdge

**Local Competitive Analysis Tool** — Analyze a place's competitive landscape from Google reviews with AI-powered insights.


## ✨ Features

| Feature | Description |
|---------|-------------|
| 🔍 **Place Search** | Google Places Autocomplete with business detection |
| 📍 **Radius Analysis** | Find competitors within configurable radius (100m - 5km) |
| 🗺️ **Interactive Map** | Visual radius circle and competitor markers with info popups |
| ✅ **Competitor Selection** | Include/exclude specific competitors before analysis |
| ⭐ **Review Mining** | Fetch up to 30 reviews per place with diverse ratings |
| 🏷️ **Topic Classification** | Bilingual (EN/IT) analysis with phrase matching & negation handling |
| 📊 **Zone Summary** | Aggregate stats (avg rating, price level, competitor count) |
| 🌊 **Blue Ocean Detection** | Identify underserved market opportunities |
| 🤖 **AI Reports** | Premium Gemini-powered strategic recommendations with Priority Action Tables |

### 🆕 Latest Updates (v1.1)

- **Map Visualization**: Blue radius circle shows analysis area; red markers for competitors
- **Competitor Selector**: Toggle competitors on/off before running analysis
- **Enhanced AI Reports**: Cleaner formatting with emoji headers, bold insights, and structured tables
- **Smart Data Filtering**: Empty topics (0 reviews) are hidden; natural language for price levels
- **Improved Topic Analysis**: Phrase-based scoring, negation handling, confidence levels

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
│   │   ├── google_places.py   # Places API integration
│   │   ├── outscraper_reviews.py  # Extended reviews (30+)
│   │   ├── analysis.py        # Topic classification
│   │   └── ai_report.py       # Gemini AI reports
│   └── config/            # API keys configuration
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
git clone https://github.com/DaMa02/LocalEdge.git
cd LocalEdge
```

### Step 2: Configure API Keys

You need **3 API keys**:

| API | Purpose | Get It |
|-----|---------|--------|
| **Google Maps** | Maps, Places Autocomplete | [Google Cloud Console](https://console.cloud.google.com/apis/credentials) |
| **Gemini** | AI report generation | [Google AI Studio](https://aistudio.google.com/apikey) |
| **Outscraper** *(optional)* | 30+ reviews per place | [Outscraper Dashboard](https://outscraper.com/) |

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
maps_api_key = "AIzaSy..."    # Your Google Maps API key

[gemini]
api_key = "AIzaSy..."          # Your Gemini API key

[outscraper]
api_key = "your_key_here"      # Optional: for 30+ reviews
```

#### Frontend Keys

```bash
# Copy template
cp frontend/env.example frontend/.env.local

# Edit with your Google Maps key
nano frontend/.env.local
```

**frontend/.env.local:**
```
NEXT_PUBLIC_GOOGLE_MAPS_API_KEY=AIzaSy...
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
    "target_place_id": "ChIJebC2jT8IOxMRQrZlcy2Xslo"
  }'
```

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

Without Outscraper, the tool uses Google's 5-review limit (still functional, but less comprehensive analysis).

## 🧪 Testing

```bash
# Activate backend venv
cd backend && source venv/bin/activate

# Run smoke test
cd ../execution
python smoke_test.py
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

### "Cannot connect to localhost:8000"
- Ensure backend is running (`uvicorn main:app --reload --port 8000`)
- Check no other service uses port 8000

### "0 reviews" displayed
- This is normal without Outscraper API key
- Google Places API returns max 5 reviews
- Add Outscraper key for 30+ reviews with diverse ratings

### Map not showing competitors
- Make sure to wait for auto-search to complete (after selecting a business)
- Check that the radius is large enough to include nearby places

## 📄 License

MIT License - feel free to use, modify, and distribute.

---

**Built with** Next.js • FastAPI • Google Places API • Gemini AI
