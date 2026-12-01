import json

from friday.config import load_config


def test_missing_file_gives_defaults(tmp_path):
    c = load_config(tmp_path / "nope.json", env={})
    assert c.wake_word == "friday"
    assert c.whisper_model == "base"
    assert not c.has_spotify and not c.has_weather and not c.has_google_search


def test_reads_file_and_lowercases_contacts(tmp_path):
    p = tmp_path / "config.json"
    p.write_text(
        json.dumps(
            {
                "OPENWEATHERMAP_API_KEY": "abc",
                "WAKE_WORD": "Jarvis",
                "CONTACTS": {" Mom ": "+91 111"},
                "ALIASES": {"Mummy": "Mom"},
                "LISTEN_SECONDS": 4,
            }
        )
    )
    c = load_config(p, env={})
    assert c.has_weather
    assert c.wake_word == "jarvis"
    assert c.contacts == {"mom": "+91 111"}
    assert c.aliases == {"mummy": "mom"}
    assert c.listen_seconds == 4.0


def test_environment_overrides_file(tmp_path):
    p = tmp_path / "config.json"
    p.write_text(json.dumps({"SPOTIFY_CLIENT_ID": "from-file", "SPOTIFY_CLIENT_SECRET": "s"}))
    c = load_config(p, env={"SPOTIFY_CLIENT_ID": "from-env"})
    assert c.spotify_client_id == "from-env"
    assert c.has_spotify
