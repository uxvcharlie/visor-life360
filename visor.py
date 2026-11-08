#!/usr/bin/env python3
"""Visor no oficial de Life360. Ayuda: python visor.py --help"""

import sys

if sys.version_info < (3, 9):
    sys.exit("Necesitas Python 3.9 o más nuevo. Descárgalo en https://www.python.org/downloads/")

from visor_life360.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
