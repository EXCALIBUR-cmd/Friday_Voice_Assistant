"""Turn a transcribed sentence into an intent.

This module is pure: no audio, no network, no side effects. That keeps the
part of Friday that most often goes wrong (understanding what was said)
easy to test.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# Things Friday can open, and what each one maps to.
WEBSITES = {
    "google": "https://www.google.com",
    "youtube": "https://www.youtube.com",
    "facebook": "https://www.facebook.com",
    "instagram": "https://www.instagram.com",
    "gmail": "https://mail.google.com",
    "github": "https://github.com",
}
LOCAL_APPS = ("whatsapp", "spotify", "notepad", "calculator", "camera")


@dataclass(frozen=True)
class Intent:
    name: str
    args: dict[str, str] = field(default_factory=dict)


def normalize(text: str) -> str:
    """Tidy Whisper output: drop edge punctuation and repeated spaces."""
    text = re.sub(r"\s+", " ", text or "").strip()
    return text.strip(" .,!?;:\"'").strip()


def strip_wake_word(text: str, wake_word: str = "friday") -> tuple[bool, str]:
    """Return (heard_wake_word, rest_of_sentence)."""
    match = re.search(rf"\b{re.escape(wake_word)}\b[\s,.!?:]*", text, re.IGNORECASE)
    if not match:
        return False, text
    return True, normalize(text[match.end() :])


def _has(word_pattern: str, text: str) -> bool:
    return re.search(rf"\b(?:{word_pattern})\b", text, re.IGNORECASE) is not None


_MESSAGE_PATTERNS = [
    # "send a whatsapp message to mom saying I'm on my way"
    r"(?:send\s+)?(?:a\s+)?(?:whatsapp|message|text)(?:\s+message)?\s+to\s+(?P<name>[\w ]+?)\s*(?:saying|that|:|,)\s*(?P<msg>.+)",
    # "whatsapp mom: I'm on my way" / "message mom saying hi"
    r"(?:whatsapp|message|text)\s+(?P<name>[\w ]+?)\s*(?:saying|that|:|,)\s*(?P<msg>.+)",
    # "tell mom that I'm on my way"
    r"(?:tell|ask)\s+(?P<name>[\w ]+?)\s+(?:that|to|about)\s+(?P<msg>.+)",
]

_EXIT = r"goodbye|good bye|exit|quit|stop listening|shut down|go to sleep"


def parse(text: str) -> Intent:
    """Map one sentence to an Intent. Unknown sentences become a search."""
    text = normalize(text)
    lower = text.lower()

    if not lower:
        return Intent("empty")

    if lower == "stop" or _has(_EXIT, lower):
        return Intent("exit")

    # Messaging comes before "open" so "tell mom to open the door" is a message.
    for pattern in _MESSAGE_PATTERNS:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            return Intent("send_message", {"contact": m["name"].strip().lower(), "message": m["msg"].strip()})
    if _has(r"whatsapp|message|text", lower) and not _has(r"open|launch|start", lower):
        return Intent("message_help")

    m = re.search(r"\b(?:open|launch|start)\s+(?:the\s+)?(?P<target>[\w ]+)", lower)
    if m:
        target = m["target"].strip()
        for site in WEBSITES:
            if re.match(rf"{site}\b", target):
                return Intent("open_website", {"name": site, "url": WEBSITES[site]})
        for app in LOCAL_APPS:
            if re.match(rf"{app}\b", target):
                return Intent("open_app", {"name": app})

    if _has(r"pause|stop the music|stop music|stop playing", lower):
        return Intent("pause_music")
    if _has(r"resume|continue playing|unpause", lower):
        return Intent("resume_music")
    if _has(r"next song|skip|next track", lower):
        return Intent("next_track")

    m = re.match(r"(?:please\s+)?play\s+(?P<song>.+?)(?:\s+on\s+spotify)?$", text, re.IGNORECASE)
    if m:
        return Intent("play_music", {"query": m["song"].strip()})

    if _has(r"weather|temperature|forecast", lower):
        m = re.search(r"\b(?:in|at|for)\s+(?P<city>[a-z][\w .'-]*?)(?:\s+(?:today|now|right now|tomorrow))?$", lower)
        return Intent("weather", {"city": m["city"].strip() if m else ""})

    m = re.match(r"(?:google|search(?:\s+for)?|look up)\s+(?P<q>.+)", text, re.IGNORECASE)
    if m:
        return Intent("search", {"query": m["q"].strip()})

    if _has(r"what time is it|the time|time now", lower):
        return Intent("time")

    return Intent("search", {"query": text})
