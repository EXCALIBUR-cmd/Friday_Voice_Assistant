"""Run Friday: `python -m friday` (voice), `--text` (keyboard) or `--native` (browser)."""

from __future__ import annotations

import argparse
import logging
import sys

from . import __version__
from .assistant import Assistant, Exit
from .config import load_config


class KeyboardListener:
    """Answers yes/no questions from the keyboard in --text mode."""

    def listen(self, seconds: float) -> str:
        return input("(yes/no) > ")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="friday", description="Friday voice assistant")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--text", action="store_true", help="type commands instead of speaking them")
    mode.add_argument("--native", action="store_true", help="run as a Chrome native messaging host")
    parser.add_argument("--config", default="config.json", help="path to config.json")
    parser.add_argument("--mute", action="store_true", help="print replies instead of speaking them")
    parser.add_argument("-v", "--verbose", action="store_true", help="show debug logs")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
    )
    config = load_config(args.config)

    if args.native:
        from .native import serve

        serve(lambda speaker: Assistant(config, speaker))
        return 0

    from .speech import Speaker

    speaker = Speaker(enabled=not args.mute)

    if args.text:
        assistant = Assistant(config, speaker, listener=KeyboardListener())
        print("Type a command (Ctrl+C to quit).")
        try:
            while True:
                assistant.handle(input("> "))
        except (Exit, EOFError, KeyboardInterrupt):
            return 0

    from .speech import Listener

    assistant = Assistant(config, speaker, listener=Listener(config.whisper_model))
    try:
        assistant.run()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
