"""Chrome native messaging host, so a browser extension can send text commands.

The protocol uses stdout for framed JSON messages, so nothing else may be
printed there: speech output is logged to stderr instead.
"""

from __future__ import annotations

import json
import logging
import struct
import sys
from typing import BinaryIO

from .assistant import Assistant, Exit

log = logging.getLogger(__name__)


def read_message(stream: BinaryIO) -> dict | None:
    header = stream.read(4)
    if len(header) < 4:
        return None
    (length,) = struct.unpack("<I", header)
    return json.loads(stream.read(length).decode("utf-8"))


def write_message(stream: BinaryIO, message: dict) -> None:
    body = json.dumps(message).encode("utf-8")
    stream.write(struct.pack("<I", len(body)))
    stream.write(body)
    stream.flush()


class StderrSpeaker:
    def __init__(self):
        self.lines: list[str] = []

    def say(self, text: str) -> None:
        self.lines.append(text)
        print(f"Friday: {text}", file=sys.stderr, flush=True)


def serve(assistant_factory, stdin: BinaryIO | None = None, stdout: BinaryIO | None = None) -> None:
    stdin = stdin or sys.stdin.buffer
    stdout = stdout or sys.stdout.buffer
    while True:
        try:
            message = read_message(stdin)
        except (json.JSONDecodeError, UnicodeDecodeError):
            write_message(stdout, {"status": "error", "error": "invalid message"})
            continue
        if message is None:
            return
        speaker = StderrSpeaker()
        assistant: Assistant = assistant_factory(speaker)
        command = str(message.get("command", ""))
        try:
            intent = assistant.handle(command)
            write_message(stdout, {"status": "ok", "intent": intent.name, "replies": speaker.lines})
        except Exit:
            write_message(stdout, {"status": "ok", "intent": "exit", "replies": speaker.lines})
            return
        except Exception as e:  # noqa: BLE001
            log.exception("Command failed")
            write_message(stdout, {"status": "error", "error": str(e)})
