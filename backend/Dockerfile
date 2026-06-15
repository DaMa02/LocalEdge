# LocalEdge Backend — FastAPI image
#
# API keys are NOT baked into the image. They are read at runtime from
# environment variables (GOOGLE_MAPS_API_KEY, GEMINI_API_KEY,
# OPENROUTER_API_KEY, OUTSCRAPER_API_KEY, LLM_*). keys.toml is intentionally
# excluded via .dockerignore — see DEPLOYMENT.md.
FROM python:3.12-slim

# Don't write .pyc files; flush stdout/stderr immediately (better container logs).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies first so this layer is cached unless requirements change.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code.
COPY . .

# FastAPI / uvicorn listens here.
EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
