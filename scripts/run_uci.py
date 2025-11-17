#!/usr/bin/env python3
"""Run Unhxman engine as UCI server."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))
from unhxman.uci import main

if __name__ == '__main__':
    main()
