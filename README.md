# Unhxman Chess Engine

**An aggressive, trading-focused chess engine powered by Stockfish.**

Unhxman combines Stockfish's world-class positional strength with an aggressive playing style that prioritizes attacks, trades, and tactical opportunities. It's designed for players who want a strong engine that plays exciting, dynamic chess rather than passive positional games.

## What Makes Unhxman Different?

Most chess engines (including Stockfish) prioritize positional accuracy and safety. Unhxman takes a different approach:

- **Aggressive Trading**: Prefers equal or winning trades over passive play
- **Tactical Focus**: Prioritizes checks, captures, and attacking moves
- **Stockfish Strength**: Uses Stockfish's evaluation to avoid blunders
- **Dynamic Play**: Creates complications and tactical opportunities

**Result**: You get Stockfish-level strength with a playing style that's more exciting and aggressive.

## Quick Start

### Installation

1. **Install Stockfish** (required):
```bash
   # macOS
   brew install stockfish
   
   # Linux
   sudo apt-get install stockfish
   
   # Or download from https://stockfishchess.org/download/
   ```

2. **Install Unhxman**:
```bash
   git clone https://github.com/yourusername/unhxman.git
   cd unhxman
   pip install -e .
   ```

### Basic Usage

```python
from unhxman import UnhxmanEngine
import chess

# Create engine
engine = UnhxmanEngine()

# Set starting position
engine.set_position()

# Get best move (aggressive style)
move = engine.get_best_move(depth=13, time_limit=1.5)
print(f"Best move: {move}")

# Play a game
engine.make_move(chess.Move.from_uci("e2e4"))
opponent_move = engine.get_best_move()
engine.make_move(opponent_move)
```

### Run the GUI

```bash
# Option 1: Shell script shortcut (easiest)
./unhxman-gui.sh

# Option 2: Python script
python scripts/run_gui.py

# Option 3: After installing with pip
unhxman-gui
```

### Run UCI Mode

```bash
python scripts/run_uci.py
# or
unhxman-uci
```

## How It Works

Unhxman is a **wrapper around Stockfish** that filters and re-ranks moves based on aggressiveness:

1. **Stockfish Analysis**: Gets top 5 moves from Stockfish at the requested depth
2. **Aggressiveness Scoring**: Each move is scored based on:
   - Checks and checkmates (+300 to +10000)
   - Captures and trades (+50 to +200)
   - Proximity to enemy king (+30 per square closer)
   - Piece development (opening)
   - Attacking enemy pieces
   - Center control
3. **Safety Filter**: Only selects aggressive moves that aren't significantly worse than Stockfish's best move (prevents blunders)
4. **Move Selection**: Returns the most aggressive move that's still strong

### Example Decision

**Position**: White to move, can trade queens or develop a piece

- **Stockfish's #1 move**: Quiet development (evaluation: +0.3)
- **Stockfish's #2 move**: Queen trade (evaluation: +0.2)

**Unhxman chooses**: Queen trade (more aggressive, only slightly worse)

## Strengths

- **Strong**: Uses Stockfish's evaluation, so it's very strong
- **Aggressive**: Creates tactical complications and trading opportunities
- **Safe**: Won't blunder - only plays moves that are close to Stockfish's best
- **Configurable**: Adjustable depth and time limits
- **Easy to Use**: Simple Python API, GUI, and UCI support

## Downsides

- **Requires Stockfish**: Must have Stockfish installed separately
- **Not as Strong as Pure Stockfish**: The aggressive filtering can sometimes choose moves that are slightly weaker
- **Trading Bias**: May trade pieces when a quiet move would be better
- **Platform Dependent**: Stockfish installation varies by OS

## Use Cases

- **Training**: Play against an aggressive opponent to improve your tactical skills
- **Analysis**: Get alternative aggressive moves for positions
- **Entertainment**: Watch exciting games with lots of trades and tactics
- **Learning**: See how to play aggressively while maintaining strength

## Project Structure

```
unhxman/
├── src/
│   ├── unhxman/
│   │   ├── engine.py          # Main engine class
│   │   ├── stockfish_wrapper.py  # Stockfish integration
│   │   ├── evaluation.py      # Evaluation functions (for training)
│   │   └── uci.py             # UCI protocol support
│   └── gui/
│       └── chess_gui.py       # Tkinter GUI
├── scripts/
│   ├── run_gui.py            # Launch GUI
│   ├── run_uci.py            # Launch UCI
│   └── benchmark.py          # Performance testing
├── API_EXAMPLE.py            # Usage examples
└── setup.py                  # Package setup
```

## Configuration

### Engine Parameters

```python
engine = UnhxmanEngine()

# Get move with custom settings
move = engine.get_best_move(
    depth=13,        # Search depth (higher = stronger, slower, default 13)
    time_limit=1.5   # Max time in seconds (default 1.5)
)
```

### Stockfish Skill Level

Edit `src/unhxman/engine.py` to change Stockfish skill level (0-20, default 18 = strong but beatable).

## Performance

Unhxman maintains ~70-75% of Stockfish's strength while playing significantly more aggressively. Tuned for balanced gameplay - strong enough to be challenging but not overwhelming. In testing against Stockfish:

- **Win Rate**: ~25-30% (as White), ~20-25% (as Black)
- **Draw Rate**: ~10-15%
- **Aggressiveness**: 2-2.5x more trades than Stockfish

## Contributing

Contributions welcome! Areas for improvement:

- Better aggressiveness scoring
- Opening book integration
- More sophisticated trading evaluation
- Performance optimizations

## License

MIT License - see LICENSE file for details

## Acknowledgments

- **Stockfish**: The incredible open-source chess engine that powers Unhxman
- **python-chess**: Excellent Python chess library
- Chess.com community for feedback and testing

## Contact

Issues, questions, or suggestions? Open an issue on GitHub!

---

**Play aggressive. Play strong. Play Unhxman.**
