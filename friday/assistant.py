"""The assistant: listens for the wake word and carries out commands."""

from __future__ import annotations

import logging
import re
from datetime import datetime

from . import intents
from .config import Config
from .contacts import find_contact
from .intents import Intent
from .skills import apps, web
from .skills.music import Spotify, SpotifyError
from .skills.web import WeatherError

log = logging.getLogger(__name__)

YES = r"yes|yeah|yep|yup|sure|correct|send it|do it|go ahead|okay|ok"

# How app and site names should be spoken and printed.
LABELS = {"youtube": "YouTube", "whatsapp": "WhatsApp", "github": "GitHub"}


def label(name: str) -> str:
    return LABELS.get(name, name.title())


class Exit(Exception):
    """Raised when the user asks Friday to stop."""


class Assistant:
    def __init__(self, config: Config, speaker, listener=None, messenger=None, spotify=None):
        self.config = config
        self.speaker = speaker
        self.listener = listener
        self._messenger = messenger
        self._spotify = spotify

    # ---- helpers -------------------------------------------------------

    def say(self, text: str) -> None:
        self.speaker.say(text)

    def confirm(self, question: str) -> bool:
        """Ask a yes/no question out loud. Without a microphone, assume no."""
        self.say(question)
        if self.listener is None:
            return False
        answer = self.listener.listen(self.config.listen_seconds).lower()
        log.info("Confirmation answer: %r", answer)
        return re.search(rf"\b(?:{YES})\b", answer) is not None

    @property
    def spotify(self) -> Spotify | None:
        if self._spotify is None and self.config.has_spotify:
            c = self.config
            self._spotify = Spotify(c.spotify_client_id, c.spotify_client_secret, c.spotify_redirect_uri)
        return self._spotify

    def _send_whatsapp(self, number: str, message: str) -> None:
        if self._messenger is not None:
            self._messenger(number, message)
            return
        from .skills.messaging import send_whatsapp

        send_whatsapp(number, message)

    # ---- commands ------------------------------------------------------

    def handle(self, text: str) -> Intent:
        """Understand and carry out one command. Returns the parsed intent."""
        intent = intents.parse(text)
        log.info("Intent: %s %s", intent.name, intent.args)
        handler = getattr(self, f"_do_{intent.name}", None)
        if handler is None:
            self.say("Sorry, I can't do that yet.")
        else:
            handler(**intent.args)
        return intent

    def _do_empty(self) -> None:
        self.say("Sorry, I didn't catch that.")

    def _do_exit(self) -> None:
        self.say("Goodbye!")
        raise Exit

    def _do_time(self) -> None:
        self.say(datetime.now().strftime("It's %I:%M %p.").replace(" 0", " "))

    def _do_open_website(self, name: str, url: str) -> None:
        self.say(f"Opening {label(name)}.")
        apps.open_website(url)

    def _do_open_app(self, name: str) -> None:
        result = apps.open_app(name)
        if result == "app":
            self.say(f"Opening {label(name)}.")
        elif result == "web":
            self.say(f"Opening {label(name)} in your browser.")
        else:
            self.say(f"I couldn't find {label(name)} on this computer.")

    def _do_message_help(self) -> None:
        self.say("Say something like: send a message to mom saying I'm on my way.")

    def _do_send_message(self, contact: str, message: str) -> None:
        match = find_contact(contact, self.config.contacts, self.config.aliases)
        if match is None:
            self.say(f"I couldn't find {contact} in your contacts. You can add them in config.json.")
            return
        # Always read the message back before sending: a misheard message can't be unsent.
        if not self.confirm(f"Send {match.name.title()} the message: {message}. Should I send it?"):
            self.say("Okay, I won't send it.")
            return
        try:
            self._send_whatsapp(match.number, message)
            self.say(f"Sent to {match.name.title()}.")
        except Exception:  # noqa: BLE001 - pywhatkit raises many kinds of errors
            log.exception("WhatsApp send failed")
            self.say("I couldn't send the message. Make sure you're logged in to WhatsApp Web.")

    def _music(self, action) -> None:
        if self.spotify is None:
            self.say("Music needs Spotify keys in config.json.")
            return
        try:
            action(self.spotify)
        except SpotifyError as e:
            self.say(str(e))
        except Exception:  # noqa: BLE001 - spotipy errors vary (auth, premium, network)
            log.exception("Spotify command failed")
            self.say("Spotify didn't respond. Playback control needs Spotify Premium.")

    def _do_play_music(self, query: str) -> None:
        def play(sp: Spotify) -> None:
            self.say(f"Playing {sp.play(query)}.")

        self._music(play)

    def _do_pause_music(self) -> None:
        self._music(lambda sp: (sp.pause(), self.say("Paused.")))

    def _do_resume_music(self) -> None:
        self._music(lambda sp: (sp.resume(), self.say("Resuming.")))

    def _do_next_track(self) -> None:
        self._music(lambda sp: (sp.next_track(), self.say("Skipping.")))

    def _do_weather(self, city: str) -> None:
        city = city or self.config.default_city
        if not city:
            self.say("Which city? Try: what's the weather in Dehradun.")
            return
        try:
            self.say(web.weather(city, self.config.openweathermap_api_key))
        except WeatherError as e:
            self.say(str(e))

    def _do_search(self, query: str) -> None:
        answer = web.search(query, self.config.google_api_key, self.config.google_cse_id)
        self.say(answer if answer else f"Here are the results for {query}.")

    # ---- main loop -----------------------------------------------------

    def run(self) -> None:
        wake = self.config.wake_word
        self.say(f"Hi, I'm {wake.title()}. Say my name when you need me.")
        while True:
            heard = self.listener.listen(self.config.listen_seconds)
            woke, rest = intents.strip_wake_word(heard, wake)
            if not woke:
                continue
            # "Friday, play Believer" works in one breath; "Friday" alone asks for the command.
            if not rest:
                self.say("Yes?")
                rest = self.listener.listen(self.config.command_seconds)
            try:
                self.handle(rest)
            except Exit:
                return
