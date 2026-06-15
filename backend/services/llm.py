"""
Provider-agnostic LLM gateway for LocalEdge.

LocalEdge originally called the Gemini REST API directly. This module decouples
report generation from any single vendor: it routes a prompt through an ordered
list of (provider, model) targets, falling back to the next target on
rate-limits or transient errors.

Supported providers:
- ``openrouter`` : OpenAI-compatible endpoint that exposes dozens of models
  (Gemini, GPT, Claude, Llama, ...) behind a single API key. Default primary.
- ``gemini``     : Google Generative Language REST API. Default fallback.

Note: this is independent of the Google Maps / Places integration, which still
uses its own Google key for geocoding, nearby search and reviews.
"""

import httpx

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import (
    LLMConfig,
    LLMTarget,
    get_gemini_key,
    get_openrouter_key,
    get_llm_config,
)
from services.http_util import request_with_retry


OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"

# OpenRouter recommends sending an app identity for usage attribution.
_OPENROUTER_REFERER = "https://github.com/DaMa02/LocalEdge"
_OPENROUTER_TITLE = "LocalEdge"


class LLMError(RuntimeError):
    """Raised when no routing target could produce a response."""


async def _call_openrouter(
    target: LLMTarget,
    prompt: str,
    system: str | None,
    temperature: float,
    max_output_tokens: int,
    client: httpx.AsyncClient,
) -> str:
    """Call an OpenRouter model via the OpenAI-compatible chat endpoint."""
    api_key = get_openrouter_key()
    if not api_key:
        raise LLMError("OpenRouter API key not configured (OPENROUTER_API_KEY).")

    messages: list[dict] = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    body = {
        "model": target.model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_output_tokens,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": _OPENROUTER_REFERER,
        "X-Title": _OPENROUTER_TITLE,
    }

    response = await request_with_retry(
        client, "POST", OPENROUTER_URL, json=body, headers=headers, timeout=90.0
    )
    data = response.json()
    try:
        text = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMError(f"Unexpected OpenRouter response: {data}") from exc
    if not text or not text.strip():
        raise LLMError("OpenRouter returned an empty response.")
    return text


async def _call_gemini(
    target: LLMTarget,
    prompt: str,
    system: str | None,
    temperature: float,
    max_output_tokens: int,
    client: httpx.AsyncClient,
) -> str:
    """Call a Gemini model via the Google Generative Language REST API."""
    api_key = get_gemini_key()
    if not api_key:
        raise LLMError("Gemini API key not configured (GEMINI_API_KEY).")

    body: dict = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": max_output_tokens,
            "topP": 0.9,
        },
    }
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}

    url = f"{GEMINI_API_BASE}/models/{target.model}:generateContent"
    response = await request_with_retry(
        client, "POST", url, params={"key": api_key}, json=body, timeout=90.0
    )
    data = response.json()
    try:
        text = data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMError(f"Unexpected Gemini response: {data}") from exc
    if not text or not text.strip():
        raise LLMError("Gemini returned an empty response.")
    return text


_BACKENDS = {
    "openrouter": _call_openrouter,
    "gemini": _call_gemini,
}


async def generate(
    prompt: str,
    *,
    system: str | None = None,
    config: LLMConfig | None = None,
) -> dict:
    """
    Generate text by routing the prompt through configured targets.

    Tries the primary target first, then the fallback, returning the first
    success. Raises ``LLMError`` only if every target fails.

    Returns:
        dict with keys ``text`` (str), ``provider`` (str), ``model`` (str).
    """
    cfg = config or get_llm_config()
    errors: list[str] = []

    async with httpx.AsyncClient() as client:
        for target in cfg.candidates():
            backend = _BACKENDS.get(target.provider)
            if backend is None:
                errors.append(f"{target.provider}: unknown provider")
                continue
            try:
                text = await backend(
                    target,
                    prompt,
                    system,
                    cfg.temperature,
                    cfg.max_output_tokens,
                    client,
                )
                return {"text": text, "provider": target.provider, "model": target.model}
            except Exception as exc:  # noqa: BLE001 - record and try next target
                errors.append(f"{target.provider}/{target.model}: {exc}")

    raise LLMError("All LLM targets failed: " + " | ".join(errors))
