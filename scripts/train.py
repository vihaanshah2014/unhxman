#!/usr/bin/env python3
"""Train Unhxman engine on Stockfish games with trading pattern analysis."""

import chess
import chess.engine
import chess.pgn
import json
from pathlib import Path
from typing import List, Tuple
import random
import sys

import numpy as np
from sklearn.linear_model import Ridge

sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))
from unhxman.board import Board
from unhxman.evaluation import Evaluation


def generate_stockfish_games(num_games: int = 1000, output_file: str = 'data/strong_engine_games.pgn'):
    """Generate games by playing Stockfish against itself."""
    stockfish_path = '/usr/local/bin/stockfish'
    if not Path(stockfish_path).exists():
        stockfish_path = 'stockfish'
    
    print(f"Generating {num_games} Stockfish games...")
    
    games = []
    with chess.engine.SimpleEngine.popen_uci(stockfish_path) as engine:
        engine.configure({"Skill Level": 20})  # Strong play
        
        for i in range(num_games):
            if (i + 1) % 50 == 0:
                print(f"  Generated {i + 1}/{num_games} games...")
            
            board = chess.Board()
            game = chess.pgn.Game()
            node = game
            
            while not board.is_game_over():
                result = engine.play(board, chess.engine.Limit(time=0.1))
                move = result.move
                board.push(move)
                node = node.add_variation(move)
            
            game.headers["Result"] = board.result()
            games.append(game)
    
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w') as f:
        for game in games:
            print(game, file=f)
    
    print(f"✓ Generated {num_games} games")
    print(f"✓ Saved to {output_path}")
    return output_path


def sample_positions_from_pgn(pgn_file: str, max_positions: int, sample_rate: int) -> List[Tuple[str, int]]:
    """Collect representative positions (FEN, move_count) from existing PGN."""
    print(f"Sampling positions from {pgn_file}...")
    positions: List[Tuple[str, int]] = []
    with open(pgn_file, 'r') as handle:
        game_count = 0
        while len(positions) < max_positions:
            game = chess.pgn.read_game(handle)
            if game is None:
                break
            game_count += 1
            board = game.board()
            move_count = 0
            for node in game.mainline():
                move = node.move
                board.push(move)
                move_count += 1
                if move_count % sample_rate != 0:
                    continue
                if random.random() < 0.5:
                    continue
                positions.append((board.fen(), move_count))
                if len(positions) >= max_positions:
                    break
    print(f"✓ Sampled {len(positions)} positions from {game_count} games")
    return positions


def evaluate_positions_with_stockfish(positions: List[Tuple[str, int]], stockfish_path: str, depth: int) -> List[Tuple[List[float], float]]:
    """Annotate sampled positions with Stockfish evaluations."""
    if ('/' in stockfish_path or stockfish_path.startswith('.')) and not Path(stockfish_path).exists():
        raise FileNotFoundError(f"Stockfish binary not found at {stockfish_path}")
    
    eval_obj = Evaluation()
    dataset: List[Tuple[List[float], float]] = []
    print(f"Running Stockfish analysis on {len(positions)} positions (depth {depth})...")
    
    with chess.engine.SimpleEngine.popen_uci(stockfish_path) as engine:
        for idx, (fen, move_count) in enumerate(positions, 1):
            board = Board(fen)
            limit = chess.engine.Limit(depth=depth)
            info = engine.analyse(board.board, limit)
            score_obj = info.get("score")
            if score_obj is None:
                continue
            cp_score = score_obj.pov(board.board.turn).score(mate_score=10000)
            if cp_score is None:
                continue
            features = eval_obj.compute_feature_vector(board, move_count)
            dataset.append((features, float(cp_score)))
            if idx % 100 == 0:
                print(f"  Analysed {idx}/{len(positions)} positions")
    print(f"✓ Built dataset with {len(dataset)} labelled positions")
    return dataset


def fit_weights(dataset: List[Tuple[List[float], float]], output_file: str) -> dict:
    """Fit a linear model that maps features to Stockfish centipawn scores."""
    if not dataset:
        raise ValueError("No data available to train weights.")
    
    X = np.array([features for features, _ in dataset])
    y = np.array([target for _, target in dataset])
    
    model = Ridge(alpha=0.5, fit_intercept=False)
    model.fit(X, y)
    
    weights = {
        feature: float(weight)
        for feature, weight in zip(Evaluation.FEATURE_ORDER, model.coef_)
    }
    
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w') as handle:
        json.dump(weights, handle, indent=2)
    
    print(f"✓ Saved trained weights to {output_path}")
    return weights


def main():
    """Main training pipeline."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Train Unhxman evaluation weights from Stockfish data')
    parser.add_argument('--num-games', type=int, default=1000,
                        help='Number of self-play games to generate if PGN missing')
    parser.add_argument('--games-file', default='data/strong_engine_games.pgn',
                        help='Input PGN file (if exists, skip generation)')
    parser.add_argument('--output', default='data/models/unhxman_weights.json',
                        help='Output weights file')
    parser.add_argument('--stockfish', default='/usr/local/bin/stockfish',
                        help='Path to Stockfish binary')
    parser.add_argument('--depth', type=int, default=16,
                        help='Analysis depth when labelling positions')
    parser.add_argument('--max-positions', type=int, default=4000,
                        help='Maximum labelled positions to collect')
    parser.add_argument('--sample-rate', type=int, default=3,
                        help='Take every Nth move when sampling positions')
    
    args = parser.parse_args()
    
    games_file = Path(args.games_file)
    if not games_file.exists():
        generate_stockfish_games(args.num_games, args.games_file)
    else:
        print(f"Using existing games file: {games_file}")
    
    positions = sample_positions_from_pgn(args.games_file, args.max_positions, args.sample_rate)
    if not positions:
        print("⚠ No positions were sampled; check input PGN.")
        return 1
    
    dataset = evaluate_positions_with_stockfish(positions, args.stockfish, args.depth)
    if not dataset:
        print("⚠ Stockfish returned no labelled data.")
        return 1
    
    fit_weights(dataset, args.output)
    
    print("\n✓ Training complete!")
    print(f"\nEngine will use weights from: {args.output}")
    return 0


if __name__ == '__main__':
    sys.exit(main())

