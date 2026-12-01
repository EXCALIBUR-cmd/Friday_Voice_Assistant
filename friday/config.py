"""Settings for Friday.

Settings come from config.json (see config.example.json). Any API key can also
be set as an environment variable with the same name, which takes precedence,
so keys never have to live in a file.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_CONFIG_PATH = Path("config.json")

SECRET_KEYS = (
    "SPOTIFY_CLIENT_ID",
    "SPOTIFY_CLIENT_SECRET",
    "SPOTIFY_REDIRECT_URI",
    "GOOGLE_API_KEY",
    "GOOGLE_CSE_ID",
    "OPENWEATHERMAP_API_KEY",
)


@dataclass
class Config:
    spotify_client_id: str = ""
    spotify_client_secret: str = ""
    spotify_redirect_uri: str = "http://127.0.0.1:8888/callback"
    google_api_key: str = ""
    google_cse_id: str = ""
    openweathermap_api_key: str = ""
    wake_word: str = "friday"
    whisper_model: str = "base"
    default_city: str = ""
    listen_seconds: float = 3.0
    command_seconds: float = 5.0
    contacts: dict[str, str] = field(default_factory=dict)
    aliases: dict[str, str] = field(default_factory=dict)

    @property
    def has_spotify(self) -> bool:
        return bool(self.spotify_client_id and self.spotify_client_secret)

    @property
    def has_google_search(self) -> bool:
        return bool(self.google_api_key and self.google_cse_id)

    @property
    def has_weather(self) -> bool:
        return bool(self.openweathermap_api_key)


def load_config(path: Path | str | None = None, env: dict[str, str] | None = None) -> Config:
    """Read config.json (if present) and apply environment overrides."""
    env = os.environ if env is None else env
    path = Path(path) if path else DEFAULT_CONFIG_PATH

    raw: dict = {}
    if path.exists():
        with path.open(encoding="utf-8") as f:
            raw = json.load(f)

    for key in SECRET_KEYS:
        if env.get(key):
            raw[key] = env[key]

    def text(key: str, default: str = "") -> str:
        value = raw.get(key, default)
        return str(value).strip() if value is not None else default

    defaults = Config()
    return Config(
        spotify_client_id=text("SPOTIFY_CLIENT_ID"),
        spotify_client_secret=text("SPOTIFY_CLIENT_SECRET"),
        spotify_redirect_uri=text("SPOTIFY_REDIRECT_URI", defaults.spotify_redirect_uri),
        google_api_key=text("GOOGLE_API_KEY"),
        google_cse_id=text("GOOGLE_CSE_ID"),
        openweathermap_api_key=text("OPENWEATHERMAP_API_KEY"),
        wake_word=text("WAKE_WORD", defaults.wake_word).lower(),
        whisper_model=text("WHISPER_MODEL", defaults.whisper_model),
        default_city=text("DEFAULT_CITY"),
        listen_seconds=float(raw.get("LISTEN_SECONDS", defaults.listen_seconds)),
        command_seconds=float(raw.get("COMMAND_SECONDS", defaults.command_seconds)),
        contacts={k.lower().strip(): str(v).strip() for k, v in raw.get("CONTACTS", {}).items()},
        aliases={k.lower().strip(): str(v).lower().strip() for k, v in raw.get("ALIASES", {}).items()},
    )
