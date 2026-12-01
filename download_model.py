"""Download a Whisper model once, so Friday can run offline afterwards.

Usage: python download_model.py [tiny|base|small|medium]   (default: base)
"""

import sys

from faster_whisper import WhisperModel

size = sys.argv[1] if len(sys.argv) > 1 else "base"
WhisperModel(size, device="cpu", compute_type="int8")
print(f"Whisper '{size}' model downloaded. Friday can now transcribe offline.")
