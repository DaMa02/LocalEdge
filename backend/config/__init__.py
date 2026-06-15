"""
Configuration module for LocalEdge backend.

Loads API keys and LLM routing settings from a TOML file and/or environment
variables. Environment variables always take precedence over the TOML file,
which makes the app deployable without a secrets file on disk (Docker, Vercel,
CI, etc.).

Provider model:
- Google Maps / Places: always required (geocoding, nearby search, reviews).
- LLM (report generation): pluggable. Default provider is OpenRouter, with
  Gemini as a fallback. See ``get_llm_config``.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path

try:
    import tomllib
except ImportError:  # Python < 3.11
    import tomli as tomllib


# ---------------------------------------------------------------------------
# LLM routing configuration
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class LLMTarget:
    """A single (provider, model) routing target."""
    provider: str  # "openrouter" | "gemini"
    model: str


@dataclass(frozen=True)
class LLMConfig:
    """Resolved LLM routing configuration (an ordered chain of targets)."""
    targets: list[LLMTarget]
    temperature: float = 0.4
    max_output_tokens: int = 1800

    def candidates(self) -> list[LLMTarget]:
        """Ordered list of routing targets to try (primary first)."""
        return list(self.targets)

    @property
    def primary(self) -> LLMTarget:
        return self.targets[0]


# Default routing chain: cheap, high-value models, vendor-diverse for
# resilience. OpenRouter primary (Chinese best-value models + Gemma), with
# direct Gemini as the final safety net.
_DEFAULT_ROUTE: list[LLMTarget] = [
    LLMTarget(provider="openrouter", model="deepseek/deepseek-v4-flash"),
    LLMTarget(provider="openrouter", model="qwen/qwen3-235b-a22b-2507"),
    LLMTarget(provider="openrouter", model="google/gemma-3-27b-it"),
    LLMTarget(provider="gemini", model="gemini-2.0-flash"),
]


# ---------------------------------------------------------------------------
# Raw config loading (TOML + env)
# ---------------------------------------------------------------------------
def _load_toml() -> dict:
    """Load keys.toml if present, else return an empty dict."""
    keys_file = Path(__file__).parent / "keys.toml"
    if not keys_file.exists():
        return {}
    with open(keys_file, "rb") as f:
        return tomllib.load(f)


_config: dict | None = None


def get_config() -> dict:
    """Get the merged configuration singleton (TOML, env applied lazily)."""
    global _config
    if _config is None:
        _config = _load_toml()
    return _config


def _from_env_or_toml(env_name: str, *toml_path: str) -> str:
    """Read a value from the environment, falling back to the TOML tree."""
    val = os.environ.get(env_name)
    if val:
        return val.strip()
    node = get_config()
    for key in toml_path:
        if not isinstance(node, dict):
            return ""
        node = node.get(key, {})
    return (node if isinstance(node, str) else "").strip()


# ---------------------------------------------------------------------------
# API keys
# ---------------------------------------------------------------------------
def get_google_maps_key() -> str:
    """Google Maps / Places API key (required)."""
    key = _from_env_or_toml("GOOGLE_MAPS_API_KEY", "google", "maps_api_key")
    if not key:
        raise ValueError(
            "Google Maps API key is missing. Set GOOGLE_MAPS_API_KEY or "
            "[google].maps_api_key in backend/config/keys.toml."
        )
    return key


def get_gemini_key() -> str:
    """Gemini API key (used by the Gemini LLM backend). May be empty."""
    return _from_env_or_toml("GEMINI_API_KEY", "gemini", "api_key")


def get_openrouter_key() -> str:
    """OpenRouter API key (used by the OpenRouter LLM backend). May be empty."""
    return _from_env_or_toml("OPENROUTER_API_KEY", "openrouter", "api_key")


def get_outscraper_key() -> str:
    """Outscraper API key (optional, for 30+ reviews)."""
    return _from_env_or_toml("OUTSCRAPER_API_KEY", "outscraper", "api_key")


# ---------------------------------------------------------------------------
# LLM routing
# ---------------------------------------------------------------------------
def _resolve_route(llm: dict) -> list[LLMTarget]:
    """
    Build the ordered routing chain.

    Priority:
    1. ``[[llm.route]]`` array of tables (provider/model) in keys.toml.
    2. Legacy flat keys: provider/model (+ fallback_provider/fallback_model).
    3. Built-in default chain.

    If LLM_PROVIDER and LLM_MODEL are both set, that target is forced to the
    front of the chain (de-duplicated) so a single env var can override the
    primary without losing the configured fallbacks.
    """
    targets: list[LLMTarget] = []

    route = llm.get("route")
    if isinstance(route, list) and route:
        for entry in route:
            if isinstance(entry, dict) and entry.get("provider") and entry.get("model"):
                targets.append(LLMTarget(provider=str(entry["provider"]).strip(),
                                         model=str(entry["model"]).strip()))

    if not targets and (llm.get("provider") and llm.get("model")):
        targets.append(LLMTarget(provider=str(llm["provider"]).strip(),
                                  model=str(llm["model"]).strip()))
        if llm.get("fallback_provider") and llm.get("fallback_model"):
            targets.append(LLMTarget(provider=str(llm["fallback_provider"]).strip(),
                                     model=str(llm["fallback_model"]).strip()))

    if not targets:
        targets = list(_DEFAULT_ROUTE)

    # Env override for the primary target.
    env_provider = (os.environ.get("LLM_PROVIDER") or "").strip()
    env_model = (os.environ.get("LLM_MODEL") or "").strip()
    if env_provider and env_model:
        forced = LLMTarget(provider=env_provider, model=env_model)
        targets = [forced] + [t for t in targets if t != forced]

    return targets


def get_llm_config() -> LLMConfig:
    """
    Resolve the LLM routing configuration.

    Precedence: environment variables > [llm] in keys.toml > defaults.

    Recognised env vars:
        LLM_PROVIDER, LLM_MODEL (force the primary target),
        LLM_TEMPERATURE, LLM_MAX_OUTPUT_TOKENS
    """
    raw = get_config().get("llm")
    llm = raw if isinstance(raw, dict) else {}

    def _float(name: str, toml_key: str, default: float) -> float:
        val = os.environ.get(name) or llm.get(toml_key)
        try:
            return float(val) if val is not None else default
        except (TypeError, ValueError):
            return default

    def _int(name: str, toml_key: str, default: int) -> int:
        val = os.environ.get(name) or llm.get(toml_key)
        try:
            return int(val) if val is not None else default
        except (TypeError, ValueError):
            return default

    return LLMConfig(
        targets=_resolve_route(llm),
        temperature=_float("LLM_TEMPERATURE", "temperature", 0.4),
        max_output_tokens=_int("LLM_MAX_OUTPUT_TOKENS", "max_output_tokens", 1800),
    )


def reset_config_cache() -> None:
    """Clear the cached TOML config (useful for tests)."""
    global _config
    _config = None
