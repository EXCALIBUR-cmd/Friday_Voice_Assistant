import pytest

from friday.assistant import Assistant, Exit
from friday.config import Config
from friday.skills import web
from friday.skills.music import SpotifyError


class FakeSpeaker:
    def __init__(self):
        self.said = []

    def say(self, text):
        self.said.append(text)


class FakeListener:
    def __init__(self, *answers):
        self.answers = list(answers)

    def listen(self, seconds):
        return self.answers.pop(0) if self.answers else ""


class FakeSpotify:
    def __init__(self, fail=None):
        self.calls = []
        self.fail = fail

    def play(self, query):
        if self.fail:
            raise self.fail
        self.calls.append(("play", query))
        return f"{query} by Someone"

    def pause(self):
        self.calls.append(("pause",))


def make(listener=None, **config):
    sent = []
    speaker = FakeSpeaker()
    cfg = Config(contacts={"mom": "+911111111111"}, aliases={"mummy": "mom"}, **config)
    a = Assistant(cfg, speaker, listener=listener, messenger=lambda n, m: sent.append((n, m)))
    return a, speaker, sent


def test_message_is_sent_only_after_a_yes():
    a, speaker, sent = make(FakeListener("yes please"))
    a.handle("send a message to mummy saying I'm on my way")
    assert sent == [("+911111111111", "I'm on my way")]
    assert "Should I send it?" in speaker.said[0]
    assert speaker.said[-1] == "Sent to Mom."


def test_message_is_not_sent_after_a_no():
    a, speaker, sent = make(FakeListener("no wait"))
    a.handle("tell mom that I'm late")
    assert sent == []
    assert speaker.said[-1] == "Okay, I won't send it."


def test_message_is_not_sent_without_a_microphone():
    a, _, sent = make(listener=None)
    a.handle("tell mom that I'm late")
    assert sent == []


def test_unknown_contact():
    a, speaker, sent = make(FakeListener("yes"))
    a.handle("tell bartholomew that hi")
    assert sent == []
    assert "couldn't find bartholomew" in speaker.said[-1]


def test_failed_send_is_reported():
    speaker = FakeSpeaker()

    def broken(number, message):
        raise RuntimeError("browser closed")

    a = Assistant(Config(contacts={"mom": "+91"}), speaker, listener=FakeListener("yes"), messenger=broken)
    a.handle("tell mom that hi")
    assert "couldn't send" in speaker.said[-1]


def test_music_without_keys_explains_what_is_missing():
    a, speaker, _ = make()
    a.handle("play believer")
    assert speaker.said == ["Music needs Spotify keys in config.json."]


def test_music_plays_and_pauses():
    spotify = FakeSpotify()
    speaker = FakeSpeaker()
    a = Assistant(Config(), speaker, spotify=spotify)
    a.handle("play believer")
    a.handle("pause")
    assert spotify.calls == [("play", "believer"), ("pause",)]
    assert speaker.said == ["Playing believer by Someone.", "Paused."]


def test_music_errors_are_spoken():
    speaker = FakeSpeaker()
    a = Assistant(Config(), speaker, spotify=FakeSpotify(fail=SpotifyError("Please open Spotify first.")))
    a.handle("play believer")
    assert speaker.said == ["Please open Spotify first."]


def test_weather_uses_default_city(monkeypatch):
    seen = {}

    def fake_weather(city, key):
        seen["city"] = city
        return "It's 20 degrees."

    monkeypatch.setattr(web, "weather", fake_weather)
    a, speaker, _ = make(default_city="Dehradun")
    a.handle("what's the weather")
    assert seen["city"] == "Dehradun"
    assert speaker.said == ["It's 20 degrees."]


def test_weather_without_a_city_asks_for_one():
    a, speaker, _ = make()
    a.handle("what's the weather")
    assert "Which city" in speaker.said[0]


def test_search_reads_the_answer(monkeypatch):
    monkeypatch.setattr(web, "search", lambda q, k, c: "Paris is the capital of France.")
    a, speaker, _ = make()
    a.handle("what is the capital of France")
    assert speaker.said == ["Paris is the capital of France."]


def test_exit_raises():
    a, speaker, _ = make()
    with pytest.raises(Exit):
        a.handle("goodbye")
    assert speaker.said == ["Goodbye!"]


def test_run_handles_wake_word_and_command_in_one_phrase(monkeypatch):
    handled = []
    a, _, _ = make(FakeListener("background noise", "Friday, open YouTube", "Friday goodbye"))
    monkeypatch.setattr("friday.skills.apps.open_website", lambda url: handled.append(url))
    a.run()
    assert handled == ["https://www.youtube.com"]


def test_run_asks_for_the_command_after_just_the_wake_word(monkeypatch):
    handled = []
    a, speaker, _ = make(FakeListener("Friday", "open youtube", "friday goodbye"))
    monkeypatch.setattr("friday.skills.apps.open_website", lambda url: handled.append(url))
    a.run()
    assert "Yes?" in speaker.said
    assert handled == ["https://www.youtube.com"]
