#!/usr/bin/env python3
"""Launch Unhxman chess GUI."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))
from gui.chess_gui import main

if __name__ == '__main__':
    main()
