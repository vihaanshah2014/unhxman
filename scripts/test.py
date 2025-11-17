#!/usr/bin/env python3
"""Test Unhxman engine against Stockfish at various skill levels."""

import chess
import chess.engine
import sys
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))
from unhxman.engine import UnhxmanEngine


def test_engine_against_stockfish(weights_file: Optional[str] = None,
                                   num_games_per_level: int = 5,
                                   skill_levels: list = [5, 10, 15, 20],
                                   time_per_move: float = 0.5):
    """Test engine against Stockfish at various skill levels."""
    stockfish_path = '/usr/local/bin/stockfish'
    if not Path(stockfish_path).exists():
        stockfish_path = 'stockfish'
    
    print("=== Testing Unhxman Engine ===\n")
    
    engine = UnhxmanEngine(weights_file)
    
    results = {}
    
    for skill_level in skill_levels:
        print(f"Testing against Stockfish (skill level {skill_level})...\n")
        
        wins = 0
        losses = 0
        draws = 0
        
        with chess.engine.SimpleEngine.popen_uci(stockfish_path) as sf:
            sf.configure({"Skill Level": skill_level})
            
            for game_num in range(1, num_games_per_level + 1):
                # Alternate colors
                we_play_white = (game_num % 2 == 1)
                
                print(f"  Game {game_num}/{num_games_per_level} ({'We play White' if we_play_white else 'We play Black'})")
                
                engine.set_position()
                board = chess.Board()
                
                move_count = 0
                while not board.is_game_over() and move_count < 200:
                    try:
                        if (board.turn == chess.WHITE) == we_play_white:
                            # Our engine's turn
                            move = engine.get_best_move(depth=4, time_limit=time_per_move * 2)
                            if move is None:
                                move = list(board.legal_moves)[0]
                            engine.make_move(move)
                            board.push(move)
                            move_count += 1
                        else:
                            # Stockfish's turn
                            result = sf.play(board, chess.engine.Limit(time=time_per_move))
                            move = result.move
                            board.push(move)
                            engine.make_move(move)
                            move_count += 1
                    except Exception as e:
                        print(f"    Error: {e}")
                        break
                
                result = board.result()
                if result == '1/2-1/2':
                    draws += 1
                    print(f"    Draw")
                elif (result == '1-0' and we_play_white) or (result == '0-1' and not we_play_white):
                    wins += 1
                    print(f"    Win")
                else:
                    losses += 1
                    print(f"    Loss")
        
        results[skill_level] = {
            'wins': wins,
            'losses': losses,
            'draws': draws,
            'total': num_games_per_level
        }
        
        win_rate = wins / num_games_per_level * 100
        score = (wins + draws * 0.5) / num_games_per_level * 100
        
        print(f"\n  Result: {wins} wins, {losses} losses, {draws} draws")
        print(f"  Win rate: {win_rate:.1f}%, Score: {score:.1f}%\n")
    
    # Summary
    print("=== Summary ===")
    for skill_level, result in results.items():
        win_rate = result['wins'] / result['total'] * 100
        score = (result['wins'] + result['draws'] * 0.5) / result['total'] * 100
        print(f"Skill {skill_level}: {win_rate:.1f}% win rate, {score:.1f}% score")
    
    return results


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Test Unhxman engine')
    parser.add_argument('--weights', default='data/models/unhxman_weights.json',
                       help='Path to weights file')
    parser.add_argument('--games', type=int, default=5,
                       help='Number of games per skill level (default: 5)')
    parser.add_argument('--time', type=float, default=0.5,
                       help='Time per move in seconds (default: 0.5)')
    parser.add_argument('--levels', nargs='+', type=int, default=[5, 10, 15, 20],
                       help='Stockfish skill levels to test (default: 5 10 15 20)')
    
    args = parser.parse_args()
    
    weights_file = args.weights if Path(args.weights).exists() else None
    
    test_engine_against_stockfish(
        weights_file=weights_file,
        num_games_per_level=args.games,
        skill_levels=args.levels,
        time_per_move=args.time
    )
    
    return 0


if __name__ == '__main__':
    sys.exit(main())

