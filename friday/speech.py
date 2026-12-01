"""Microphone input, offline transcription and spoken replies.

Heavy libraries are imported only when first used, so the rest of Friday
(and its tests) work on machines without audio hardware.
"""

from __future__ import annotations

import logging
import time

log = logging.getLogger(__name__)

SAMPLE_RATE = 16_000


class Speaker:
    """Text-to-speech through pyttsx3, with a print fallback."""

    def __init__(self, rate: int | None = None, enabled: bool = True):
        self._engine = None
        self._rate = rate
        self.enabled = enabled

    def say(self, text: str) -> None:
        print(f"Friday: {text}", flush=True)
        if not self.enabled:
            return
        if self._engine is None:
            import pyttsx3

            self._engine = pyttsx3.init()
            if self._rate:
                self._engine.setProperty("rate", self._rate)
        self._engine.say(text)
        self._engine.runAndWait()


class Listener:
    """Records from the microphone and transcribes with faster-whisper.

    The Whisper model is loaded once and reused; loading it on every phrase
    was the main cause of v1's slow responses.
    """

    def __init__(self, model_size: str = "base"):
        self.model_size = model_size
        self._model = None

    @property
    def model(self):
        if self._model is None:
            from faster_whisper import WhisperModel

            log.info("Loading Whisper model '%s'...", self.model_size)
            self._model = WhisperModel(self.model_size, device="cpu", compute_type="int8")
        return self._model

    def record(self, seconds: float):
        import numpy as np
        import sounddevice as sd

        frames = sd.rec(int(seconds * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=1, dtype="int16")
        sd.wait()
        return frames.flatten().astype(np.float32) / 32768.0

    def transcribe(self, audio) -> str:
        start = time.perf_counter()
        segments, _ = self.model.transcribe(audio, language="en", beam_size=1, vad_filter=True)
        text = " ".join(s.text for s in segments).strip()
        log.debug("Heard %r in %.2fs", text, time.perf_counter() - start)
        return text

    def listen(self, seconds: float) -> str:
        try:
            return self.transcribe(self.record(seconds))
        except Exception:  # noqa: BLE001 - a bad microphone read should not kill the loop
            log.exception("Could not record or transcribe audio")
            return ""
