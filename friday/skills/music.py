"""Spotify playback control (needs Spotify Premium for playback commands)."""

from __future__ import annotations

import logging

log = logging.getLogger(__name__)

SCOPE = "user-modify-playback-state user-read-playback-state"


class SpotifyError(Exception):
    """A problem worth telling the user about."""


class Spotify:
    def __init__(self, client_id: str, client_secret: str, redirect_uri: str, client=None):
        self._auth = (client_id, client_secret, redirect_uri)
        self._client = client

    @property
    def client(self):
        # One client for the whole session; v1 rebuilt it (and re-authenticated) on every command.
        if self._client is None:
            import spotipy
            from spotipy.oauth2 import SpotifyOAuth

            client_id, client_secret, redirect_uri = self._auth
            self._client = spotipy.Spotify(
                auth_manager=SpotifyOAuth(
                    client_id=client_id,
                    client_secret=client_secret,
                    redirect_uri=redirect_uri,
                    scope=SCOPE,
                    open_browser=True,
                )
            )
        return self._client

    def _device_id(self) -> str:
        devices = self.client.devices().get("devices", [])
        if not devices:
            raise SpotifyError("I can't find an open Spotify app. Please open Spotify first.")
        active = next((d for d in devices if d.get("is_active")), devices[0])
        return active["id"]

    def play(self, query: str) -> str:
        results = self.client.search(q=query, limit=1, type="track")
        tracks = results.get("tracks", {}).get("items", [])
        if not tracks:
            raise SpotifyError(f"I couldn't find {query} on Spotify.")
        track = tracks[0]
        self.client.start_playback(device_id=self._device_id(), uris=[track["uri"]])
        return f"{track['name']} by {track['artists'][0]['name']}"

    def pause(self) -> None:
        self.client.pause_playback()

    def resume(self) -> None:
        self.client.start_playback(device_id=self._device_id())

    def next_track(self) -> None:
        self.client.next_track()
