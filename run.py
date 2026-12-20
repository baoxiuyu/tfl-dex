#!/usr/bin/env python3
"""Zero-install entry point.

Usage:
    python run.py info --data data/london_multiplex
    python run.py impact --data data/london_multiplex --out out
    python run.py top -n 10 --data data/london_multiplex
    python run.py simulate                      # local browser what-if simulator

It simply puts ./src on sys.path and calls tfl_dex.cli.main, so no pip
installation is needed (the standard library is the only runtime dependency).
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from tfl_dex.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
