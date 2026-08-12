# Author: RawNuke
# Copyright (c) 2026 RawNuke. All rights reserved.

"""Run gpxlint with 'python3 -m gpxlint'."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
