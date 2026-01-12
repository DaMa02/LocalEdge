# How to Run LocalEdge Locally

This directive explains how to set up and run the LocalEdge application on your local machine.

## Prerequisites

- **Node.js** 18+ (for frontend)
- **Python** 3.10+ (for backend)
- **Google Cloud API Keys**:
  - Maps JavaScript API
  - Places API (New)
- **Gemini API Key** (for AI reports)

---

## Step 1: Clone and Navigate

```bash
cd /path/to/LocalEdgeANtiGravity
```

---

## Step 2: Configure API Keys

### Backend Keys

1. Copy the template:
   ```bash
   cp backend/config/keys.example.toml backend/config/keys.toml
   ```

2. Edit `backend/config/keys.toml`:
   ```toml
   [google]
   maps_api_key = "YOUR_GOOGLE_MAPS_API_KEY"

   [gemini]
   api_key = "YOUR_GEMINI_API_KEY"
   ```

### Frontend Keys

1. Create `.env.local` in `frontend/`:
   ```bash
   cd frontend
   cp env.example .env.local
   ```

2. Edit `.env.local`:
   ```
   NEXT_PUBLIC_API_URL=http://localhost:8000
   NEXT_PUBLIC_GOOGLE_MAPS_API_KEY=YOUR_GOOGLE_MAPS_API_KEY
   ```

---

## Step 3: Start Backend

```bash
# From project root
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Backend runs at: `http://localhost:8000`

---

## Step 4: Start Frontend

```bash
# From project root
cd frontend

# Install dependencies
npm install

# Run dev server
npm run dev
```

Frontend runs at: `http://localhost:3000`

---

## Step 5: Verify

1. Open `http://localhost:3000` in browser
2. Type a location in the search box
3. Click "Search nearby places"
4. Select a place and click "Analyze this place"
5. View the AI report and analysis

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "Google Maps API key missing" | Check `frontend/.env.local` has `NEXT_PUBLIC_GOOGLE_MAPS_API_KEY` |
| Backend connection refused | Ensure backend is running on port 8000 |
| "Configuration file not found" | Copy `keys.example.toml` to `keys.toml` |
| Places not loading | Verify Google Places API (New) is enabled in GCP |

---

## Quick Commands

```bash
# Start backend (macOS/Linux)
cd backend && source venv/bin/activate && uvicorn main:app --reload

# Start frontend
cd frontend && npm run dev
```
