"""
Unhxman Engine API Example

Simple examples showing how to use the Unhxman chess engine API.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from unhxman import UnhxmanEngine
import chess


def basic_usage():
    """Basic engine usage example."""
    engine = UnhxmanEngine()
    engine.set_position()
    
    move = engine.get_best_move(depth=15, time_limit=2.0)
    print(f"Best move: {move}")
    
    engine.close()


def with_context_manager():
    """Using engine as context manager (automatic cleanup)."""
    with UnhxmanEngine() as engine:
        engine.set_position()
        
        move, score = engine.get_best_move_with_score(depth=15, time_limit=2.0)
        print(f"Best move: {move}, Evaluation: {score / 100:.2f} pawns")


def play_game():
    """Play a simple game example."""
    engine = UnhxmanEngine()
    engine.set_position()
    
    board = chess.Board()
    while not engine.is_game_over():
        move = engine.get_best_move(depth=12, time_limit=1.0)
        if move:
            engine.make_move(move)
            board.push(move)
            print(f"Move: {board.san(move)}")
            print(f"Evaluation: {engine.get_evaluation() / 100:.2f} pawns")
        else:
            break
    
    print(f"Game result: {engine.get_result()}")
    engine.close()


def custom_position():
    """Analyze a custom position."""
    engine = UnhxmanEngine()
    
    # Set custom position from FEN
    fen = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1"
    engine.set_position(fen)
    
    move = engine.get_best_move(depth=15, time_limit=2.0)
    eval_score = engine.get_evaluation()
    
    print(f"Position FEN: {engine.get_fen()}")
    print(f"Best move: {move}")
    print(f"Evaluation: {eval_score / 100:.2f} pawns")
    print(f"Legal moves: {len(engine.get_legal_moves())}")
    
    engine.close()


if __name__ == "__main__":
    print("=== Basic Usage ===")
    basic_usage()
    
    print("\n=== Context Manager ===")
    with_context_manager()
    
    print("\n=== Custom Position ===")
    custom_position()

