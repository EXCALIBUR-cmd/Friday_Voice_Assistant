"""Web search and weather."""

from __future__ import annotations

import logging
import urllib.parse
import webbrowser

import requests

log = logging.getLogger(__name__)

GOOGLE_CSE_URL = "https://www.googleapis.com/customsearch/v1"
WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"


def search(query: str, api_key: str = "", cse_id: str = "", session=requests) -> str | None:
    """Return a short spoken answer, or None after opening results in the browser.

    With Google Custom Search keys Friday reads the top result aloud. Without
    them (or if the API fails) it opens a normal Google search instead, so
    search always does something useful.
    """
    if api_key and cse_id:
        try:
            r = session.get(GOOGLE_CSE_URL, params={"key": api_key, "cx": cse_id, "q": query, "num": 1}, timeout=10)
            r.raise_for_status()
            items = r.json().get("items", [])
            if items:
                return items[0].get("snippet", "").replace("\n", " ").strip() or items[0].get("title")
        except requests.RequestException as e:
            log.warning("Google search failed: %s", e)
    webbrowser.open("https://www.google.com/search?q=" + urllib.parse.quote_plus(query))
    return None


class WeatherError(Exception):
    pass


def weather(city: str, api_key: str, session=requests) -> str:
    if not api_key:
        raise WeatherError("Weather needs an OpenWeatherMap key in config.json.")
    try:
        r = session.get(WEATHER_URL, params={"q": city, "appid": api_key, "units": "metric"}, timeout=10)
    except requests.RequestException as e:
        log.warning("Weather request failed: %s", e)
        raise WeatherError("I couldn't reach the weather service right now.") from e
    if r.status_code == 404:
        raise WeatherError(f"I couldn't find a place called {city}.")
    if r.status_code == 401:
        raise WeatherError("The OpenWeatherMap key was rejected. New keys can take a couple of hours to start working.")
    if not r.ok:
        raise WeatherError("I couldn't get the weather right now.")
    data = r.json()
    temp = round(data["main"]["temp"])
    feels = round(data["main"].get("feels_like", temp))
    desc = data["weather"][0]["description"]
    place = data.get("name") or city.title()
    return f"It's {temp} degrees and {desc} in {place}, feels like {feels}."
