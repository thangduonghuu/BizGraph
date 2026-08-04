"""App-wide settings (not per-project) — currently just the Anthropic API
key, entered once via the Settings UI and stored server-side in
data/settings.json (gitignored, never echoed back to the browser)."""

from __future__ import annotations

import os

import orjson

from bizgraph import config


def load_settings() -> dict:
    if not config.SETTINGS_PATH.exists():
        return {}
    return orjson.loads(config.SETTINGS_PATH.read_bytes())


def save_settings(**kwargs) -> None:
    config.ensure_data_dirs()
    current = load_settings()
    for key, value in kwargs.items():
        if value is None:
            current.pop(key, None)
        else:
            current[key] = value
    config.SETTINGS_PATH.write_bytes(orjson.dumps(current, option=orjson.OPT_INDENT_2))


def get_anthropic_api_key() -> str | None:
    stored = load_settings().get("anthropic_api_key")
    if stored:
        return stored
    return os.environ.get(config.ANTHROPIC_API_KEY_ENV_VAR)


def anthropic_key_is_set() -> bool:
    return get_anthropic_api_key() is not None
