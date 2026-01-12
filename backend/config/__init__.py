"""
Configuration module for LocalEdge backend.
Loads API keys from TOML configuration file.
"""

import os
from pathlib import Path

try:
    import tomllib
except ImportError:
    import tomli as tomllib


def load_keys() -> dict:
    """
    Load API keys from keys.toml file.
    
    Returns:
        dict: Configuration dictionary with API keys
        
    Raises:
        FileNotFoundError: If keys.toml doesn't exist
        ValueError: If required keys are missing
    """
    config_dir = Path(__file__).parent
    keys_file = config_dir / "keys.toml"
    
    if not keys_file.exists():
        raise FileNotFoundError(
            f"Configuration file not found: {keys_file}\n"
            f"Please copy keys.example.toml to keys.toml and fill in your API keys."
        )
    
    with open(keys_file, "rb") as f:
        config = tomllib.load(f)
    
    # Validate required keys
    google_key = config.get("google", {}).get("maps_api_key", "")
    gemini_key = config.get("gemini", {}).get("api_key", "")
    
    if not google_key:
        raise ValueError("Google Maps API key is missing in keys.toml")
    if not gemini_key:
        raise ValueError("Gemini API key is missing in keys.toml")
    
    return config


# Singleton config instance
_config = None


def get_config() -> dict:
    """Get the configuration singleton."""
    global _config
    if _config is None:
        _config = load_keys()
    return _config


def get_google_maps_key() -> str:
    """Get Google Maps API key."""
    return get_config()["google"]["maps_api_key"]


def get_gemini_key() -> str:
    """Get Gemini API key."""
    return get_config()["gemini"]["api_key"]


def get_outscraper_key() -> str:
    """Get Outscraper API key (optional)."""
    return get_config().get("outscraper", {}).get("api_key", "")
