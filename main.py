"""Kept so `python main.py` still works. The code now lives in the friday/ package."""

import sys

from friday.__main__ import main

if __name__ == "__main__":
    sys.exit(main())
