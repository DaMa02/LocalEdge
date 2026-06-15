"""
Unit tests for the provider-agnostic LLM gateway (``services.llm``).

All network access is mocked with ``respx``; no real HTTP calls are made. The
routing chain is built by hand (``LLMConfig`` / ``LLMTarget``) and passed
explicitly to ``generate`` so each test controls the exact fallback order.
Fake API keys are injected via env vars so the backends do not short-circuit on
"key not configured".
"""

import sys
from pathlib import Path

import httpx
import pytest
import respx

sys.path.insert(0, str(Path(__file__).parent.parent))

import config
from services import llm
from services.llm import OPENROUTER_URL, GEMINI_API_BASE, LLMError


@pytest.fixture(autouse=True)
def _fake_keys(monkeypatch):
    """Provide fake API keys so OpenRouter/Gemini backends are not skipped."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key")
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    config.reset_config_cache()
    yield
    config.reset_config_cache()


@pytest.fixture(autouse=True)
def _no_backoff_sleep(monkeypatch):
    """Make the retry backoff instantaneous so fallback tests stay fast."""
    async def _instant(_seconds):
        return None

    # request_with_retry sleeps via ``asyncio.sleep`` imported in http_util.
    import services.http_util as http_util

    monkeypatch.setattr(http_util.asyncio, "sleep", _instant)


def _openrouter_payload(text: str) -> dict:
    return {"choices": [{"message": {"content": text}}]}


def _gemini_payload(text: str) -> dict:
    return {"candidates": [{"content": {"parts": [{"text": text}]}}]}


def _gemini_url(model: str) -> str:
    return f"{GEMINI_API_BASE}/models/{model}:generateContent"


# ---------------------------------------------------------------------------
# (a) _call_openrouter happy path
# ---------------------------------------------------------------------------
@respx.mock
async def test_call_openrouter_returns_message_content():
    """A 200 response yields choices[0].message.content."""
    respx.post(OPENROUTER_URL).mock(
        return_value=httpx.Response(200, json=_openrouter_payload("hello world"))
    )

    target = config.LLMTarget(provider="openrouter", model="deepseek/deepseek-v4-flash")
    async with httpx.AsyncClient() as client:
        text = await llm._call_openrouter(
            target,
            prompt="hi",
            system=None,
            temperature=0.4,
            max_output_tokens=128,
            client=client,
        )

    assert text == "hello world"


# ---------------------------------------------------------------------------
# (b) generate() falls back to the second target when the primary fails
# ---------------------------------------------------------------------------
@respx.mock
async def test_generate_falls_back_to_second_target():
    """A failing primary (repeated 500) routes to the next target."""
    # Primary OpenRouter model: always 500 (a RETRYABLE_STATUS, so it is
    # retried up to the max attempts and ultimately fails the target).
    or_route = respx.post(OPENROUTER_URL).mock(
        return_value=httpx.Response(500, json={"error": "boom"})
    )
    # Secondary Gemini model: succeeds.
    fallback_model = "gemini-2.0-flash"
    gem_route = respx.post(_gemini_url(fallback_model)).mock(
        return_value=httpx.Response(200, json=_gemini_payload("from gemini"))
    )

    cfg = config.LLMConfig(
        targets=[
            config.LLMTarget(provider="openrouter", model="deepseek/deepseek-v4-flash"),
            config.LLMTarget(provider="gemini", model=fallback_model),
        ]
    )

    result = await llm.generate("summarise", config=cfg)

    assert result == {
        "text": "from gemini",
        "provider": "gemini",
        "model": fallback_model,
    }
    # Primary was actually attempted (and retried) before the fallback.
    assert or_route.called
    assert gem_route.called


# ---------------------------------------------------------------------------
# (c) generate() raises LLMError when every target fails
# ---------------------------------------------------------------------------
@respx.mock
async def test_generate_raises_when_all_targets_fail():
    """If no target succeeds, an LLMError is raised summarising the failures."""
    respx.post(OPENROUTER_URL).mock(
        return_value=httpx.Response(500, json={"error": "boom"})
    )
    fallback_model = "gemini-2.0-flash"
    respx.post(_gemini_url(fallback_model)).mock(
        return_value=httpx.Response(503, json={"error": "unavailable"})
    )

    cfg = config.LLMConfig(
        targets=[
            config.LLMTarget(provider="openrouter", model="deepseek/deepseek-v4-flash"),
            config.LLMTarget(provider="gemini", model=fallback_model),
        ]
    )

    with pytest.raises(LLMError) as excinfo:
        await llm.generate("summarise", config=cfg)

    # The error message aggregates per-target failures.
    assert "All LLM targets failed" in str(excinfo.value)


# ---------------------------------------------------------------------------
# (d) Gemini response parsing
# ---------------------------------------------------------------------------
@respx.mock
async def test_call_gemini_parses_candidate_text():
    """Gemini text is read from candidates[0].content.parts[0].text."""
    model = "gemini-2.0-flash"
    respx.post(_gemini_url(model)).mock(
        return_value=httpx.Response(200, json=_gemini_payload("gemini says hi"))
    )

    target = config.LLMTarget(provider="gemini", model=model)
    async with httpx.AsyncClient() as client:
        text = await llm._call_gemini(
            target,
            prompt="hi",
            system="be brief",
            temperature=0.4,
            max_output_tokens=128,
            client=client,
        )

    assert text == "gemini says hi"


# ---------------------------------------------------------------------------
# (e) 429 is retried (the headline reason the gateway exists), then recovers
# ---------------------------------------------------------------------------
@respx.mock
async def test_rate_limit_429_is_retried_then_succeeds():
    """Two 429s followed by a 200 recover on the same target (no fallback)."""
    route = respx.post(OPENROUTER_URL).mock(
        side_effect=[
            httpx.Response(429, json={"error": "rate limited"}),
            httpx.Response(429, json={"error": "rate limited"}),
            httpx.Response(200, json=_openrouter_payload("recovered")),
        ]
    )

    cfg = config.LLMConfig(
        targets=[config.LLMTarget(provider="openrouter", model="deepseek/deepseek-v4-flash")]
    )
    result = await llm.generate("hi", config=cfg)

    assert result["text"] == "recovered"
    assert result["provider"] == "openrouter"
    assert route.call_count == 3  # retried twice, succeeded on the third


# ---------------------------------------------------------------------------
# (f) non-retryable 4xx fails fast (no retry) and routes to the fallback
# ---------------------------------------------------------------------------
@respx.mock
async def test_non_retryable_401_fails_fast_and_falls_back():
    """A 401 must NOT be retried; the chain moves to the next target at once."""
    or_route = respx.post(OPENROUTER_URL).mock(
        return_value=httpx.Response(401, json={"error": "invalid key"})
    )
    fallback_model = "gemini-2.0-flash"
    gem_route = respx.post(_gemini_url(fallback_model)).mock(
        return_value=httpx.Response(200, json=_gemini_payload("from gemini"))
    )

    cfg = config.LLMConfig(
        targets=[
            config.LLMTarget(provider="openrouter", model="deepseek/deepseek-v4-flash"),
            config.LLMTarget(provider="gemini", model=fallback_model),
        ]
    )
    result = await llm.generate("hi", config=cfg)

    assert result["provider"] == "gemini"
    assert or_route.call_count == 1  # fail fast: exactly one attempt, no retries
    assert gem_route.called


# ---------------------------------------------------------------------------
# (g) malformed / empty provider responses raise LLMError (and trigger fallback)
# ---------------------------------------------------------------------------
@respx.mock
async def test_empty_openrouter_content_raises_llmerror():
    """A 200 with empty content is treated as a failure, not a valid answer."""
    respx.post(OPENROUTER_URL).mock(
        return_value=httpx.Response(200, json=_openrouter_payload("   "))
    )
    target = config.LLMTarget(provider="openrouter", model="deepseek/deepseek-v4-flash")
    async with httpx.AsyncClient() as client:
        with pytest.raises(LLMError):
            await llm._call_openrouter(
                target, prompt="hi", system=None,
                temperature=0.4, max_output_tokens=128, client=client,
            )


@respx.mock
async def test_malformed_primary_response_falls_back():
    """choices=[] (content-filtered/empty) on the primary routes to the fallback."""
    respx.post(OPENROUTER_URL).mock(
        return_value=httpx.Response(200, json={"choices": []})
    )
    fallback_model = "gemini-2.0-flash"
    respx.post(_gemini_url(fallback_model)).mock(
        return_value=httpx.Response(200, json=_gemini_payload("rescued"))
    )

    cfg = config.LLMConfig(
        targets=[
            config.LLMTarget(provider="openrouter", model="deepseek/deepseek-v4-flash"),
            config.LLMTarget(provider="gemini", model=fallback_model),
        ]
    )
    result = await llm.generate("hi", config=cfg)
    assert result == {"text": "rescued", "provider": "gemini", "model": fallback_model}
