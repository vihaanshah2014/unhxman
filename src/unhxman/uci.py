"""UCI (Universal Chess Interface) protocol implementation."""

import sys
import chess
from typing import Optional
from .engine import UnhxmanEngine


class UCIEngine:
    """UCI protocol interface for Unhxman engine."""
    
    def __init__(self, weights_file: Optional[str] = None):
        """Initialize UCI engine."""
        self.engine = UnhxmanEngine(weights_file)
        self.search_depth = 5
        self.search_time = 10.0
        self.running = True
    
    def run(self):
        """Run UCI protocol main loop."""
        while self.running:
            try:
                line = input().strip()
                if not line:
                    continue
                
                self.process_command(line)
            except EOFError:
                break
            except Exception as e:
                print(f"Error: {e}", file=sys.stderr)
    
    def process_command(self, command: str):
        """Process a UCI command."""
        parts = command.split()
        if not parts:
            return
        
        cmd = parts[0].lower()
        
        if cmd == "uci":
            self.handle_uci()
        elif cmd == "isready":
            self.handle_isready()
        elif cmd == "ucinewgame":
            self.handle_ucinewgame()
        elif cmd == "position":
            self.handle_position(parts[1:])
        elif cmd == "go":
            self.handle_go(parts[1:])
        elif cmd == "stop":
            self.handle_stop()
        elif cmd == "quit":
            self.handle_quit()
        elif cmd == "setoption":
            self.handle_setoption(parts[1:])
    
    def handle_uci(self):
        """Handle 'uci' command."""
        print("id name Unhxman")
        print("id author vihaanisuganda")
        print("option name Depth type spin default 5 min 1 max 10")
        print("option name TimeLimit type string default 10.0")
        print("uciok")
    
    def handle_isready(self):
        """Handle 'isready' command."""
        print("readyok")
    
    def handle_ucinewgame(self):
        """Handle 'ucinewgame' command."""
        self.engine.set_position()
    
    def handle_position(self, args: list):
        """Handle 'position' command."""
        if not args:
            return
        
        if args[0] == "startpos":
            self.engine.set_position()
            args = args[1:]
        elif args[0] == "fen":
            if len(args) >= 7:
                fen = " ".join(args[1:7])
                self.engine.set_position(fen)
                args = args[7:]
            else:
                return
        
        # Parse moves
        if args and args[0] == "moves":
            moves = args[1:]
            for move_str in moves:
                try:
                    move = chess.Move.from_uci(move_str)
                    self.engine.make_move(move)
                except:
                    pass
    
    def handle_go(self, args: list):
        """Handle 'go' command."""
        depth = self.search_depth
        time_limit = self.search_time
        movetime = None
        
        i = 0
        while i < len(args):
            if args[i] == "depth" and i + 1 < len(args):
                depth = int(args[i + 1])
                i += 2
            elif args[i] == "movetime" and i + 1 < len(args):
                movetime = int(args[i + 1]) / 1000.0
                i += 2
            elif args[i] == "wtime" and i + 1 < len(args):
                wtime = int(args[i + 1]) / 1000.0
                if self.engine.stockfish.board.turn == chess.WHITE:
                    time_limit = wtime / 20.0
                i += 2
            elif args[i] == "btime" and i + 1 < len(args):
                btime = int(args[i + 1]) / 1000.0
                if self.engine.stockfish.board.turn == chess.BLACK:
                    time_limit = btime / 20.0
                i += 2
            else:
                i += 1
        
        if movetime:
            time_limit = movetime
        
        move = self.engine.get_best_move(depth=depth, time_limit=time_limit)
        
        if move:
            print(f"bestmove {move.uci()}")
        else:
            print("bestmove 0000")
    
    def handle_stop(self):
        """Handle 'stop' command."""
        pass
    
    def handle_quit(self):
        """Handle 'quit' command."""
        self.running = False
    
    def handle_setoption(self, args: list):
        """Handle 'setoption' command."""
        if len(args) >= 3 and args[0] == "name" and args[2] == "value":
            option_name = args[1]
            option_value = args[3] if len(args) > 3 else None
            
            if option_name == "Depth":
                self.search_depth = int(option_value) if option_value else 5
            elif option_name == "TimeLimit":
                self.search_time = float(option_value) if option_value else 10.0


def main():
    """Main entry point for UCI engine."""
    import sys
    weights_file = sys.argv[1] if len(sys.argv) > 1 else None
    engine = UCIEngine(weights_file)
    engine.run()


if __name__ == "__main__":
    main()

