import io
import struct

from friday.assistant import Assistant
from friday.config import Config
from friday.native import read_message, serve, write_message


def frame(payload: bytes) -> bytes:
    return struct.pack("<I", len(payload)) + payload


def read_all(buf: bytes) -> list[dict]:
    stream, out = io.BytesIO(buf), []
    while (msg := read_message(stream)) is not None:
        out.append(msg)
    return out


def test_round_trip():
    buf = io.BytesIO()
    write_message(buf, {"command": "open youtube"})
    buf.seek(0)
    assert read_message(buf) == {"command": "open youtube"}


def test_serve_replies_with_intent_and_words(monkeypatch):
    monkeypatch.setattr("friday.skills.apps.open_website", lambda url: None)
    stdin = io.BytesIO(frame(b'{"command": "open youtube"}') + frame(b"not json") + frame(b'{"command": "goodbye"}'))
    stdout = io.BytesIO()
    serve(lambda speaker: Assistant(Config(), speaker), stdin, stdout)
    replies = read_all(stdout.getvalue())
    assert replies[0] == {"status": "ok", "intent": "open_website", "replies": ["Opening YouTube."]}
    assert replies[1]["status"] == "error"
    assert replies[2]["intent"] == "exit"
