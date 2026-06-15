# Deployment

LocalEdge is two independently deployable pieces:

- **`backend/`** — a FastAPI app (`main:app`) served by uvicorn on port `8000`.
- **`frontend/`** — a Next.js app served on port `3000`.

The deployment below targets a managed split (frontend on Vercel, backend on a
container host). A local `docker compose` setup is included as an alternative.
The actual deploy — accounts, billing, DNS — is performed by you with your own
provider accounts; the steps here just describe what to configure.

## Secrets

No API keys are committed to this repository. The backend reads them at runtime
from environment variables (with `keys.toml` as a local-dev fallback that is
git-ignored and excluded from the Docker image):

| Variable | Purpose | Required |
|---|---|---|
| `GOOGLE_MAPS_API_KEY` | Google Maps / Places (geocoding, nearby search, reviews) | yes |
| `OPENROUTER_API_KEY` | Primary LLM provider for report generation | one LLM key |
| `GEMINI_API_KEY` | Fallback LLM provider | one LLM key |
| `OUTSCRAPER_API_KEY` | Extended reviews for the target place | optional |
| `LLM_PROVIDER`, `LLM_MODEL`, `LLM_TEMPERATURE`, `LLM_MAX_OUTPUT_TOKENS` | Override LLM routing | optional |
| `CORS_ALLOW_ORIGINS` | Comma-separated allowed frontend origins (defaults to localhost) | optional |

The frontend needs two **public**, build-time values (they are inlined into the
browser bundle, so they are visible to clients by design — never put a
server-side secret here):

| Variable | Purpose |
|---|---|
| `NEXT_PUBLIC_API_URL` | Base URL of the backend API |
| `NEXT_PUBLIC_GOOGLE_MAPS_API_KEY` | Browser-side Maps key (restrict it by HTTP referrer in the Google Cloud console) |

## Frontend — Vercel

1. Import the repository in Vercel and set the project root to `frontend/`.
2. Framework preset: **Next.js** (auto-detected; `vercel.json` pins it).
3. Add the environment variables under **Settings → Environment Variables**:
   - `NEXT_PUBLIC_API_URL` → the public URL of your deployed backend
     (e.g. `https://localedge-api.onrender.com`).
   - `NEXT_PUBLIC_GOOGLE_MAPS_API_KEY` → your referrer-restricted Maps key.
4. Deploy. Because these are `NEXT_PUBLIC_*` values baked in at build time,
   redeploy after changing them.

## Backend — Render / Railway / Fly

Any container or Python host works. The app exposes port `8000` and starts with:

```
uvicorn main:app --host 0.0.0.0 --port 8000
```

**Render / Railway** (using `backend/Dockerfile`):

1. Create a new Web Service from the repo, root directory `backend/`.
2. Render/Railway detects the `Dockerfile` automatically. (Without Docker, set
   the build command to `pip install -r requirements.txt` and the start command
   to the uvicorn line above — bind to the platform's `$PORT` if it injects one.)
3. Add the backend environment variables from the table above
   (`GOOGLE_MAPS_API_KEY` and at least one LLM key).
4. After the backend is live, copy its public URL into the frontend's
   `NEXT_PUBLIC_API_URL` on Vercel.

**Fly.io** (using `backend/Dockerfile`):

1. From `backend/`, run `fly launch` and accept the detected Dockerfile.
2. Set secrets: `fly secrets set GOOGLE_MAPS_API_KEY=... OPENROUTER_API_KEY=...`
   (and any others you need).
3. `fly deploy`.

> CORS: the backend allows `http://localhost:3000` / `http://127.0.0.1:3000` by
> default. For a hosted frontend, set the `CORS_ALLOW_ORIGINS` env var to a
> comma-separated list of allowed origins (e.g.
> `CORS_ALLOW_ORIGINS=https://localedge.vercel.app`) — no code change needed.

## Alternative — local docker-compose

Bring both services up together from the repo root:

```
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend:  http://localhost:8000  (health check: `/api/health`)

Pass the keys via your host environment or an (uncommitted) `.env` file next to
`docker-compose.yml`:

```
GOOGLE_MAPS_API_KEY=...
GEMINI_API_KEY=...
OPENROUTER_API_KEY=...
OUTSCRAPER_API_KEY=...
NEXT_PUBLIC_GOOGLE_MAPS_API_KEY=...
```

That `.env` is already covered by `.gitignore` — keep secrets out of version
control.
