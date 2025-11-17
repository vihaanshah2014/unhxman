#!/usr/bin/env python3
"""Live benchmark: Unhxman vs Stockfish - streams games to PGN."""

import chess
import chess.engine
import chess.pgn
import sys
from pathlib import Path
from typing import Callable, Optional
from datetime import datetime
import queue
import threading

sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))
from unhxman.engine import UnhxmanEngine

GuiCallback = Optional[Callable[[dict], None]]


def benchmark_live(weights_file: Optional[str] = None,
                   num_games: int = 3,
                   skill_level: int = 10,
                   time_per_move: float = 1.0,
                   output_pgn: str = 'unhxman_vs_stockfish_benchmark.pgn',
                   stockfish_path: str = '/usr/local/bin/stockfish',
                   engine_depth: int = 4,
                   engine_time_factor: float = 1.5,
                   gui_callback: GuiCallback = None):
    """
    Live benchmark: Unhxman vs Stockfish, streaming to PGN and optionally GUI.
    
    Args:
        weights_file: Path to weights file
        num_games: Number of games to play
        skill_level: Stockfish skill level (0-20)
        time_per_move: Time per move in seconds
        output_pgn: Output PGN file path
        stockfish_path: Path to Stockfish executable (falls back to system default)
        engine_depth: Search depth for Unhxman
        engine_time_factor: Multiplier applied to time_per_move for Unhxman think time
        gui_callback: Optional callable to receive live update events
    """
    candidate = Path(stockfish_path)
    if not candidate.exists():
        default_path = Path('/usr/local/bin/stockfish')
        if default_path.exists():
            candidate = default_path
        else:
            candidate = Path('stockfish')
    
    print("=" * 70)
    print("UNHXMAN VS STOCKFISH BENCHMARK")
    print("=" * 70)
    print(f"Games: {num_games}")
    print(f"Stockfish Skill Level: {skill_level}")
    print(f"Time per move: {time_per_move}s")
    print(f"Unhxman depth: {engine_depth} (factor {engine_time_factor}x)")
    print(f"Output: {output_pgn}")
    print("=" * 70)
    print()
    
    engine = UnhxmanEngine(weights_file)
    
    output_path = Path(output_pgn)
    games_written = 0
    
    with chess.engine.SimpleEngine.popen_uci(str(candidate)) as sf:
        sf.configure({"Skill Level": skill_level})
        
        for game_num in range(1, num_games + 1):
            print(f"\n{'='*70}")
            print(f"GAME {game_num}/{num_games}")
            print(f"{'='*70}\n")
            
            # Alternate colors
            unhxman_plays_white = (game_num % 2 == 1)
            color_str = "White" if unhxman_plays_white else "Black"
            print(f"Unhxman plays: {color_str}\n")
            
            engine.set_position()
            board = chess.Board()
            if gui_callback:
                gui_callback({
                    'type': 'game_start',
                    'game': game_num,
                    'unhxman_white': unhxman_plays_white,
                    'skill': skill_level,
                    'fen': board.fen()
                })
            move_history = []
            
            move_count = 0
            while not board.is_game_over() and move_count < 200:
                is_unhxman_turn = (board.turn == chess.WHITE) == unhxman_plays_white
                player_name = "Unhxman" if is_unhxman_turn else "Stockfish"
                
                try:
                    if is_unhxman_turn:
                        # Unhxman's turn
                        print(f"  Move {move_count + 1}: {player_name} thinking...", end=" ", flush=True)
                        think_time = max(0.05, time_per_move * engine_time_factor)
                        move = engine.get_best_move(depth=engine_depth, time_limit=think_time)
                        if move is None:
                            move = list(board.legal_moves)[0]
                        engine.make_move(move)
                        board.push(move)
                        move_history.append(move)
                        print(f"plays {move.uci()}")
                        if gui_callback:
                            gui_callback({
                                'type': 'move',
                                'game': game_num,
                                'player': player_name,
                                'move': move.uci(),
                                'move_count': move_count + 1,
                                'fen': board.fen()
                            })
                    else:
                        # Stockfish's turn
                        print(f"  Move {move_count + 1}: {player_name} thinking...", end=" ", flush=True)
                        result = sf.play(board, chess.engine.Limit(time=time_per_move))
                        move = result.move
                        board.push(move)
                        engine.make_move(move)
                        move_history.append(move)
                        print(f"plays {move.uci()}")
                        if gui_callback:
                            gui_callback({
                                'type': 'move',
                                'game': game_num,
                                'player': player_name,
                                'move': move.uci(),
                                'move_count': move_count + 1,
                                'fen': board.fen()
                            })
                    
                    move_count += 1
                    
                    # Save game every 10 moves
                    if move_count % 10 == 0:
                        save_game_to_pgn(board, move_history, game_num, skill_level,
                                       unhxman_plays_white, output_path, append=True)
                        print(f"    ... {move_count} moves played - saved to {output_path}")
                
                except Exception as e:
                    print(f"\n    Error: {e}")
                    break
            
            # Final save
            result = board.result()
            if result == '1/2-1/2':
                result_str = "Draw"
            elif (result == '1-0' and unhxman_plays_white) or (result == '0-1' and not unhxman_plays_white):
                result_str = "Unhxman wins!"
            else:
                result_str = "Stockfish wins"
            
            print(f"\n  Game over after {move_count} moves: {result_str}")
            if gui_callback:
                gui_callback({
                    'type': 'game_end',
                    'game': game_num,
                    'result': result_str,
                    'fen': board.fen()
                })
            
            # Save final game
            save_game_to_pgn(board, move_history, game_num, skill_level,
                           unhxman_plays_white, output_path, append=True)
            games_written += 1
            print(f"  Saved to {output_path}")
    
    # Summary
    print(f"\n{'='*70}")
    print("BENCHMARK COMPLETE")
    print(f"{'='*70}")
    print(f"Games played: {games_written}")
    print(f"PGN file: {output_path.absolute()}")
    print(f"{'='*70}\n")
    if gui_callback:
        gui_callback({
            'type': 'complete',
            'games_played': games_written,
            'output': str(output_path.absolute())
        })


def save_game_to_pgn(board: chess.Board, move_history: list, game_num: int,
                     skill_level: int, unhxman_plays_white: bool,
                     output_file: Path, append: bool = False):
    """Save game to PGN file."""
    game = chess.pgn.Game()
    game.headers["Event"] = "Unhxman vs Stockfish Benchmark"
    game.headers["Site"] = "Local"
    game.headers["Date"] = datetime.now().strftime("%Y.%m.%d")
    game.headers["Round"] = str(game_num)
    game.headers["White"] = "Unhxman" if unhxman_plays_white else "Stockfish"
    game.headers["Black"] = "Stockfish" if unhxman_plays_white else "Unhxman"
    game.headers["Result"] = board.result() if board.is_game_over() else "*"
    game.headers["StockfishSkill"] = str(skill_level)
    
    # Build game tree
    node = game
    for move in move_history:
        node = node.add_variation(move)
    
    # Write to file
    mode = 'a' if append and output_file.exists() else 'w'
    with open(output_file, mode) as f:
        if append and output_file.exists() and output_file.stat().st_size > 0:
            f.write("\n\n")  # Separate games
        print(game, file=f, end="\n\n")


class BenchmarkGUI:
    """Minimal Tkinter GUI viewer for live benchmark games."""
    
    SQUARE_SIZE = 72
    BOARD_SIZE = SQUARE_SIZE * 8
    PIECES = {
        'K': '♔', 'Q': '♕', 'R': '♖', 'B': '♗', 'N': '♘', 'P': '♙',
        'k': '♚', 'q': '♛', 'r': '♜', 'b': '♝', 'n': '♞', 'p': '♟'
    }
    
    def __init__(self):
        import tkinter as tk
        from tkinter import ttk
        
        self.tk = tk
        self.ttk = ttk
        self.root = tk.Tk()
        self.root.title("Unhxman vs Stockfish - Live Benchmark")
        self.queue: "queue.Queue[dict]" = queue.Queue()
        self.board = chess.Board()
        self._build_ui()
    
    def _build_ui(self):
        tk = self.tk
        ttk = self.ttk
        main = ttk.Frame(self.root, padding=10)
        main.grid(row=0, column=0)
        
        self.canvas = tk.Canvas(main, width=self.BOARD_SIZE, height=self.BOARD_SIZE, bg="#f0d9b5")
        self.canvas.grid(row=0, column=0, padx=(0, 12))
        
        side = ttk.Frame(main)
        side.grid(row=0, column=1, sticky=tk.N)
        
        self.status_label = ttk.Label(side, text="Waiting for benchmark...", font=("Arial", 14, "bold"))
        self.status_label.pack(pady=(0, 10))
        
        self.log = tk.Text(side, width=38, height=28, state=tk.DISABLED)
        self.log.pack()
        
        self.update_board(self.board.fen())
    
    def start(self, runner: Callable[[Callable[[dict], None]], None]):
        thread = threading.Thread(target=runner, args=(self.queue.put,), daemon=True)
        thread.start()
        self._poll_queue()
        self.root.mainloop()
    
    def _poll_queue(self):
        while not self.queue.empty():
            event = self.queue.get()
            self._handle_event(event)
        self.root.after(100, self._poll_queue)
    
    def _handle_event(self, event: dict):
        etype = event.get('type')
        if etype == 'game_start':
            fen = event.get('fen')
            self.board = chess.Board(fen) if fen else chess.Board()
            self.update_board(self.board.fen())
            color = 'White' if event.get('unhxman_white') else 'Black'
            self.status_label.config(text=f"Game {event.get('game')} | Unhxman as {color}")
            self._log(f"Game {event.get('game')} started (Stockfish skill {event.get('skill')}).")
        elif etype == 'move':
            fen = event.get('fen')
            if fen:
                self.update_board(fen)
            self._log(f"Move {event.get('move_count')}: {event.get('player')} played {event.get('move')}")
        elif etype == 'game_end':
            fen = event.get('fen')
            if fen:
                self.update_board(fen)
            self._log(f"Game {event.get('game')} finished - {event.get('result')}")
            self.status_label.config(text=f"Game {event.get('game')} finished")
        elif etype == 'complete':
            self._log(f"Benchmark complete. Games: {event.get('games_played')} | PGN: {event.get('output')}")
            self.status_label.config(text="Benchmark complete")
    
    def _log(self, message: str):
        self.log.config(state=self.tk.NORMAL)
        self.log.insert(self.tk.END, message + "\n")
        self.log.see(self.tk.END)
        self.log.config(state=self.tk.DISABLED)
    
    def update_board(self, fen: str):
        board = chess.Board(fen)
        self.canvas.delete("all")
        for row in range(8):
            for col in range(8):
                x1 = col * self.SQUARE_SIZE
                y1 = row * self.SQUARE_SIZE
                x2 = x1 + self.SQUARE_SIZE
                y2 = y1 + self.SQUARE_SIZE
                color = "#f0d9b5" if (row + col) % 2 == 0 else "#b58863"
                self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="")
        for square in chess.SQUARES:
            piece = board.piece_at(square)
            if not piece:
                continue
            row = 7 - chess.square_rank(square)
            col = chess.square_file(square)
            x = col * self.SQUARE_SIZE + self.SQUARE_SIZE // 2
            y = row * self.SQUARE_SIZE + self.SQUARE_SIZE // 2
            piece_char = self.PIECES.get(piece.symbol(), '?')
            self.canvas.create_text(x, y, text=piece_char, font=("Arial", 40), fill="black")


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Unhxman vs Stockfish Live Benchmark')
    parser.add_argument('--weights', default='data/models/unhxman_weights.json',
                       help='Path to weights file')
    parser.add_argument('--games', type=int, default=3,
                       help='Number of games (default: 3)')
    parser.add_argument('--skill', type=int, default=10,
                       help='Stockfish skill level 0-20 (default: 10)')
    parser.add_argument('--time', type=float, default=1.0,
                       help='Time per move in seconds (default: 1.0)')
    parser.add_argument('--output', default='unhxman_vs_stockfish_benchmark.pgn',
                       help='Output PGN file (default: unhxman_vs_stockfish_benchmark.pgn)')
    parser.add_argument('--stockfish', default='/usr/local/bin/stockfish',
                       help='Path to Stockfish executable')
    parser.add_argument('--engine-depth', type=int, default=4,
                       help='Search depth for Unhxman (default: 4)')
    parser.add_argument('--engine-time-factor', type=float, default=1.5,
                       help='Multiplier on time per move for Unhxman (default: 1.5x)')
    parser.add_argument('--gui', action='store_true',
                       help='Display live games in a GUI window')
    
    args = parser.parse_args()
    
    weights_file = args.weights if Path(args.weights).exists() else None
    
    if args.gui:
        viewer = BenchmarkGUI()
        
        def runner(callback):
            benchmark_live(
                weights_file=weights_file,
                num_games=args.games,
                skill_level=args.skill,
                time_per_move=args.time,
                output_pgn=args.output,
                stockfish_path=args.stockfish,
                engine_depth=args.engine_depth,
                engine_time_factor=args.engine_time_factor,
                gui_callback=callback
            )
        
        viewer.start(runner)
        return 0
    
    benchmark_live(
        weights_file=weights_file,
        num_games=args.games,
        skill_level=args.skill,
        time_per_move=args.time,
        output_pgn=args.output,
        stockfish_path=args.stockfish,
        engine_depth=args.engine_depth,
        engine_time_factor=args.engine_time_factor
    )
    
    return 0


if __name__ == '__main__':
    sys.exit(main())


