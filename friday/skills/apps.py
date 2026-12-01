"""Open websites and desktop apps on Windows, macOS or Linux."""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
import sys
import webbrowser

log = logging.getLogger(__name__)

# How to launch each app on each platform. Entries are tried in order.
_WINDOWS = {
    "whatsapp": [["explorer.exe", r"shell:AppsFolder\5319275A.WhatsAppDesktop_cv1g1gvanyjgm!App"]],
    "spotify": [["cmd", "/c", "start", "", "spotify:"]],
    "notepad": [["notepad.exe"]],
    "calculator": [["calc.exe"]],
    "camera": [["cmd", "/c", "start", "", "microsoft.windows.camera:"]],
}
_MAC = {
    "whatsapp": [["open", "-a", "WhatsApp"]],
    "spotify": [["open", "-a", "Spotify"]],
    "notepad": [["open", "-a", "TextEdit"]],
    "calculator": [["open", "-a", "Calculator"]],
    "camera": [["open", "-a", "Photo Booth"]],
}
_LINUX = {
    "whatsapp": [],
    "spotify": [["spotify"]],
    "notepad": [["gedit"], ["xdg-open", os.path.expanduser("~")]],
    "calculator": [["gnome-calculator"], ["kcalc"]],
    "camera": [["cheese"]],
}
_WEB_FALLBACK = {
    "whatsapp": "https://web.whatsapp.com",
    "spotify": "https://open.spotify.com",
}


def _commands_for(app: str) -> list[list[str]]:
    if sys.platform.startswith("win"):
        table = _WINDOWS
    elif sys.platform == "darwin":
        table = _MAC
    else:
        table = _LINUX
    return table.get(app, [])


def open_website(url: str) -> None:
    webbrowser.open(url)


def open_app(app: str) -> str:
    """Open an app. Returns 'app', 'web' or 'failed' to say what happened."""
    for cmd in _commands_for(app):
        if not sys.platform.startswith("win") and shutil.which(cmd[0]) is None:
            continue
        try:
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return "app"
        except OSError as e:
            log.debug("Could not run %s: %s", cmd, e)
    if app in _WEB_FALLBACK:
        webbrowser.open(_WEB_FALLBACK[app])
        return "web"
    return "failed"
