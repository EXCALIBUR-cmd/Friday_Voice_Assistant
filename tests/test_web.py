import pytest
import requests

from friday.skills import web


class FakeResponse:
    def __init__(self, status=200, data=None):
        self.status_code = status
        self._data = data or {}

    @property
    def ok(self):
        return self.status_code < 400

    def json(self):
        return self._data

    def raise_for_status(self):
        if not self.ok:
            raise requests.HTTPError(str(self.status_code))


class FakeSession:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = []

    def get(self, url, params=None, timeout=None):
        self.calls.append((url, params))
        if self.error:
            raise self.error
        return self.response


WEATHER = {"name": "Dehradun", "main": {"temp": 18.6, "feels_like": 17.2}, "weather": [{"description": "clear sky"}]}


def test_weather_sentence():
    s = FakeSession(FakeResponse(200, WEATHER))
    assert web.weather("dehradun", "key", session=s) == "It's 19 degrees and clear sky in Dehradun, feels like 17."
    assert s.calls[0][0].startswith("https://")


@pytest.mark.parametrize(
    "status, message",
    [(404, "couldn't find a place called atlantis"), (401, "key was rejected"), (500, "couldn't get the weather")],
)
def test_weather_errors(status, message):
    with pytest.raises(web.WeatherError, match=message):
        web.weather("atlantis", "key", session=FakeSession(FakeResponse(status)))


def test_weather_network_error():
    with pytest.raises(web.WeatherError, match="couldn't reach"):
        web.weather("pune", "key", session=FakeSession(error=requests.ConnectionError()))


def test_weather_without_key():
    with pytest.raises(web.WeatherError, match="OpenWeatherMap key"):
        web.weather("pune", "")


def test_search_reads_top_snippet(monkeypatch):
    opened = []
    monkeypatch.setattr(web.webbrowser, "open", opened.append)
    s = FakeSession(FakeResponse(200, {"items": [{"snippet": "Mount Everest is\nthe highest.", "title": "Everest"}]}))
    assert web.search("highest mountain", "key", "cx", session=s) == "Mount Everest is the highest."
    assert opened == []


def test_search_without_keys_opens_the_browser(monkeypatch):
    opened = []
    monkeypatch.setattr(web.webbrowser, "open", opened.append)
    assert web.search("cheap flights to goa") is None
    assert opened == ["https://www.google.com/search?q=cheap+flights+to+goa"]


def test_search_falls_back_to_browser_when_the_api_fails(monkeypatch):
    opened = []
    monkeypatch.setattr(web.webbrowser, "open", opened.append)
    s = FakeSession(FakeResponse(403))
    assert web.search("news", "key", "cx", session=s) is None
    assert len(opened) == 1
