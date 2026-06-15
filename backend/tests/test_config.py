"""
Unit tests for the configuration module (``config``).

These tests never touch the on-disk ``keys.toml``: they either force an empty
merged config (to exercise the built-in defaults) or monkeypatch
``config.get_config`` to inject a controlled config tree. Environment variables
are set/cleared via ``monkeypatch`` so precedence rules can be asserted in
isolation.
"""

import sys
from pathlib import Path

import pytest

# The backend package is laid out as ``backend/config`` and ``backend/services``
# (no top-level package), matching how ``services.llm`` imports ``config``.
sys.path.insert(0, str(Path(__file__).parent.parent))

import config


# Environment variables that influence config resolution; cleared before each
# test so the host environment never leaks into assertions.
_RELEVANT_ENV = (
    "LLM_PROVIDER",
    "LLM_MODEL",
    "LLM_TEMPERATURE",
    "LLM_MAX_OUTPUT_TOKENS",
    "OPENROUTER_API_KEY",
    "GEMINI_API_KEY",
    "GOOGLE_MAPS_API_KEY",
    "OUTSCRAPER_API_KEY",
)


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    """Clear config-relevant env vars and the cached TOML before each test."""
    for name in _RELEVANT_ENV:
        monkeypatch.delenv(name, raising=False)
    config.reset_config_cache()
    yield
    config.reset_config_cache()


def _force_empty_config(monkeypatch):
    """Make ``get_config`` return an empty tree (as if keys.toml were absent)."""
    monkeypatch.setattr(config, "get_config", lambda: {})


def _force_config(monkeypatch, tree: dict):
    """Make ``get_config`` return a controlled config tree."""
    monkeypatch.setattr(config, "get_config", lambda: tree)


# ---------------------------------------------------------------------------
# get_llm_config
# ---------------------------------------------------------------------------
def test_default_route_is_four_target_chain(monkeypatch):
    """With no toml and no env override, the built-in default chain applies."""
    _force_empty_config(monkeypatch)

    cfg = config.get_llm_config()
    candidates = cfg.candidates()

    # The resolver returns exactly the built-in default chain (single source of
    # truth); asserting against _DEFAULT_ROUTE avoids a brittle slug change-detector.
    assert candidates == config._DEFAULT_ROUTE
    # Structural invariants that hold regardless of the specific models chosen:
    assert len(candidates) == 4
    assert candidates[0] == cfg.primary
    assert cfg.primary.provider == "openrouter"     # a cheap OpenRouter model leads
    assert candidates[-1].provider == "gemini"      # Gemini is the final safety net
    assert len(set(candidates)) == len(candidates)  # no duplicate targets
    # Defaults for the scalar knobs.
    assert cfg.temperature == 0.4
    assert cfg.max_output_tokens == 1800


def test_env_override_forces_primary_and_dedupes(monkeypatch):
    """LLM_PROVIDER + LLM_MODEL force the primary and de-duplicate the chain."""
    _force_empty_config(monkeypatch)
    # Force a target that already exists in the default chain (its last entry) so
    # we can assert de-duplication: it should move to the head, not appear twice.
    forced = config._DEFAULT_ROUTE[-1]
    monkeypatch.setenv("LLM_PROVIDER", forced.provider)
    monkeypatch.setenv("LLM_MODEL", forced.model)

    cfg = config.get_llm_config()
    candidates = cfg.candidates()

    assert cfg.primary == forced
    assert candidates[0] == forced
    # Forced target was already present -> moved to head, not duplicated.
    assert len(candidates) == len(config._DEFAULT_ROUTE)
    assert candidates.count(forced) == 1
    # The remaining targets keep their original relative order behind the forced one.
    assert candidates[1:] == [t for t in config._DEFAULT_ROUTE if t != forced]


def test_legacy_flat_keys_route(monkeypatch):
    """Legacy provider/model (+ fallback_*) keys resolve to a two-target chain."""
    _force_config(
        monkeypatch,
        {"llm": {
            "provider": "gemini", "model": "gemini-2.0-flash",
            "fallback_provider": "openrouter", "fallback_model": "qwen/qwen3-235b-a22b-2507",
        }},
    )
    candidates = config.get_llm_config().candidates()
    assert candidates == [
        config.LLMTarget(provider="gemini", model="gemini-2.0-flash"),
        config.LLMTarget(provider="openrouter", model="qwen/qwen3-235b-a22b-2507"),
    ]


def test_env_provider_without_model_keeps_default(monkeypatch):
    """LLM_PROVIDER alone (no LLM_MODEL) must NOT force a primary."""
    _force_empty_config(monkeypatch)
    monkeypatch.setenv("LLM_PROVIDER", "gemini")  # no LLM_MODEL set

    candidates = config.get_llm_config().candidates()
    assert candidates == config._DEFAULT_ROUTE


def test_route_table_parsed_from_config(monkeypatch):
    """A ``[[llm.route]]`` array of tables is parsed into ordered targets."""
    _force_config(
        monkeypatch,
        {
            "llm": {
                "route": [
                    {"provider": "openrouter", "model": "qwen/qwen3-235b-a22b-2507"},
                    {"provider": "gemini", "model": "gemini-2.0-flash"},
                ],
                "temperature": 0.7,
                "max_output_tokens": 512,
            }
        },
    )

    cfg = config.get_llm_config()
    candidates = cfg.candidates()

    assert candidates == [
        config.LLMTarget(provider="openrouter", model="qwen/qwen3-235b-a22b-2507"),
        config.LLMTarget(provider="gemini", model="gemini-2.0-flash"),
    ]
    # Scalar knobs come from the same [llm] table.
    assert cfg.temperature == 0.7
    assert cfg.max_output_tokens == 512


def test_env_keys_take_precedence_over_toml(monkeypatch):
    """Env vars for API keys win over values in the (mocked) toml tree."""
    _force_config(
        monkeypatch,
        {
            "openrouter": {"api_key": "toml-openrouter-key"},
            "google": {"maps_api_key": "toml-maps-key"},
        },
    )
    monkeypatch.setenv("OPENROUTER_API_KEY", "env-openrouter-key")
    monkeypatch.setenv("GOOGLE_MAPS_API_KEY", "env-maps-key")

    assert config.get_openrouter_key() == "env-openrouter-key"
    assert config.get_google_maps_key() == "env-maps-key"


def test_keys_fall_back_to_toml_when_env_absent(monkeypatch):
    """Without env vars, key getters read from the (mocked) toml tree."""
    _force_config(
        monkeypatch,
        {
            "openrouter": {"api_key": "toml-openrouter-key"},
            "google": {"maps_api_key": "toml-maps-key"},
        },
    )

    assert config.get_openrouter_key() == "toml-openrouter-key"
    assert config.get_google_maps_key() == "toml-maps-key"


# ---------------------------------------------------------------------------
# get_google_maps_key
# ---------------------------------------------------------------------------
def test_google_maps_key_raises_when_missing(monkeypatch):
    """A missing Google Maps key is a hard error."""
    _force_empty_config(monkeypatch)  # no toml value, and env is cleared

    with pytest.raises(ValueError):
        config.get_google_maps_key()
