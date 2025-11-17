"""Chess GUI for playing against Unhxman engine."""

import tkinter as tk
from tkinter import ttk, messagebox
import chess
import threading
import time
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from unhxman.engine import UnhxmanEngine


class ChessGUI:
    """Chess GUI application."""
    
    SQUARE_SIZE = 70
    BOARD_SIZE = SQUARE_SIZE * 8
    
    # Unicode chess pieces
    PIECES = {
        'K': '♔', 'Q': '♕', 'R': '♖', 'B': '♗', 'N': '♘', 'P': '♙',
        'k': '♚', 'q': '♛', 'r': '♜', 'b': '♝', 'n': '♞', 'p': '♟'
    }
    
    def __init__(self, root):
        """Initialize GUI."""
        self.root = root
        self.root.title("Unhxman Chess Engine")
        self.root.geometry("900x750")
        
        # Initialize engine
        self.engine = None
        self.engine_thread = None
        self.thinking = False
        
        # Game state
        self.board = chess.Board()
        self.user_color = chess.WHITE
        self.selected_square = None
        self.valid_moves = []
        self.last_move = None
        
        # Drag and drop state
        self.dragging = False
        self.drag_piece = None
        self.drag_square = None
        self.drag_x = 0
        self.drag_y = 0
        
        # Create UI
        self.create_widgets()
        self.update_board()
        
        # Start engine initialization
        self.initialize_engine()
    
    def create_widgets(self):
        """Create GUI widgets."""
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Left panel - Board
        board_frame = ttk.Frame(main_frame)
        board_frame.grid(row=0, column=0, padx=10)
        
        self.canvas = tk.Canvas(
            board_frame,
            width=self.BOARD_SIZE,
            height=self.BOARD_SIZE,
            bg="#f0d9b5"
        )
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self.on_mouse_press)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_release)
        
        # Right panel - Controls
        control_frame = ttk.Frame(main_frame)
        control_frame.grid(row=0, column=1, sticky=(tk.N, tk.S), padx=10)
        
        # Title
        title_label = ttk.Label(
            control_frame,
            text="Unhxman Engine",
            font=("Arial", 18, "bold")
        )
        title_label.pack(pady=5)
        
        subtitle_label = ttk.Label(
            control_frame,
            text="Aggressive Edition",
            font=("Arial", 10, "italic"),
            foreground="red"
        )
        subtitle_label.pack(pady=0)
        
        # Color selection
        color_frame = ttk.LabelFrame(control_frame, text="Play As", padding=10)
        color_frame.pack(pady=10, fill=tk.X)
        
        self.color_var = tk.StringVar(value="white")
        ttk.Radiobutton(color_frame, text="White", variable=self.color_var,
                       value="white", command=self.on_color_change).pack(anchor=tk.W)
        ttk.Radiobutton(color_frame, text="Black", variable=self.color_var,
                       value="black", command=self.on_color_change).pack(anchor=tk.W)
        
        # Engine status
        status_frame = ttk.LabelFrame(control_frame, text="Engine Status", padding=10)
        status_frame.pack(pady=10, fill=tk.X)
        
        self.status_label = ttk.Label(status_frame, text="Loading engine...", foreground="orange")
        self.status_label.pack()
        
        # Evaluation bar
        eval_frame = ttk.LabelFrame(control_frame, text="Evaluation", padding=10)
        eval_frame.pack(pady=10, fill=tk.X)
        
        self.eval_label = ttk.Label(eval_frame, text="Eval: +0.0", font=("Arial", 10))
        self.eval_label.pack()
        
        self.eval_bar = tk.Canvas(eval_frame, width=200, height=20, bg="white", relief=tk.SUNKEN, borderwidth=2)
        self.eval_bar.pack(pady=5)
        self.eval_bar_rect = None
        
        # Game info
        info_frame = ttk.LabelFrame(control_frame, text="Game Info", padding=10)
        info_frame.pack(pady=10, fill=tk.X)
        
        self.turn_label = ttk.Label(info_frame, text="Turn: White", font=("Arial", 12))
        self.turn_label.pack()
        
        self.move_count_label = ttk.Label(info_frame, text="Move: 0", font=("Arial", 10))
        self.move_count_label.pack()
        
        self.trade_pref_label = ttk.Label(info_frame, text="Trade Preference: 100%", font=("Arial", 9), foreground="blue")
        self.trade_pref_label.pack()
        
        # Move history
        history_frame = ttk.LabelFrame(control_frame, text="Move History", padding=10)
        history_frame.pack(pady=10, fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(history_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.history_text = tk.Text(history_frame, height=10, width=25, yscrollcommand=scrollbar.set)
        self.history_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.history_text.yview)
        
        # Buttons
        button_frame = ttk.Frame(control_frame)
        button_frame.pack(pady=10, fill=tk.X)
        
        ttk.Button(button_frame, text="New Game", command=self.new_game).pack(fill=tk.X, pady=2)
        ttk.Button(button_frame, text="Undo Move", command=self.undo_move).pack(fill=tk.X, pady=2)
        ttk.Button(button_frame, text="Hint", command=self.show_hint).pack(fill=tk.X, pady=2)
    
    def initialize_engine(self):
        """Initialize engine in background thread."""
        def init():
            try:
                time.sleep(0.5)  # Small delay
                weights_file = 'data/models/unhxman_weights.json'
                if Path(weights_file).exists():
                    self.engine = UnhxmanEngine(weights_file)
                else:
                    self.engine = UnhxmanEngine()
                
                self.root.after(0, lambda: self.status_label.config(text="Engine ready!", foreground="green"))
                
                if self.user_color == chess.BLACK:
                    self.root.after(500, self.engine_move)
            except Exception as e:
                self.root.after(0, lambda: self.status_label.config(text=f"Error: {str(e)}", foreground="red"))
        
        thread = threading.Thread(target=init, daemon=True)
        thread.start()
    
    def update_evaluation_bar(self, eval_score: int):
        """Update evaluation bar."""
        # Normalize evaluation to -10 to +10 pawns for display
        max_eval = 1000
        normalized = max(-max_eval, min(max_eval, eval_score)) / max_eval
        
        # Update label
        eval_pawns = eval_score / 100.0
        self.eval_label.config(text=f"Eval: {eval_pawns:+.1f}")
        
        # Update bar (green for positive, red for negative)
        self.eval_bar.delete("all")
        width = 200
        height = 20
        center = width // 2
        
        if normalized >= 0:
            # Positive (green)
            self.eval_bar.create_rectangle(center, 0, center + int(normalized * center), height, fill="green", outline="")
        else:
            # Negative (red)
            self.eval_bar.create_rectangle(center + int(normalized * center), 0, center, height, fill="red", outline="")
        
        # Center line
        self.eval_bar.create_line(center, 0, center, height, fill="black", width=2)
    
    def update_trade_preference(self, move_count: int):
        """Update trade preference display."""
        trade_pref = max(0.0, 1.0 - (move_count / 80.0))
        self.trade_pref_label.config(text=f"Trade Preference: {trade_pref*100:.0f}%")
    
    def update_board(self):
        """Update board display."""
        self.canvas.delete("all")
        
        # Draw board squares
        for row in range(8):
            for col in range(8):
                x1 = col * self.SQUARE_SIZE
                y1 = row * self.SQUARE_SIZE
                x2 = x1 + self.SQUARE_SIZE
                y2 = y1 + self.SQUARE_SIZE
                
                # Alternate colors
                color = "#f0d9b5" if (row + col) % 2 == 0 else "#b58863"
                self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="")
        
        # Draw pieces
        for square in chess.SQUARES:
            piece = self.board.piece_at(square)
            if piece:
                # Convert square to display coordinates
                if self.user_color == chess.WHITE:
                    display_row = 7 - chess.square_rank(square)
                    display_col = chess.square_file(square)
                else:
                    display_row = chess.square_rank(square)
                    display_col = 7 - chess.square_file(square)
                
                x = display_col * self.SQUARE_SIZE + self.SQUARE_SIZE // 2
                y = display_row * self.SQUARE_SIZE + self.SQUARE_SIZE // 2
                
                piece_char = self.PIECES.get(piece.symbol(), '?')
                self.canvas.create_text(x, y, text=piece_char, font=("Arial", 40), fill="black" if piece.color == chess.WHITE else "black")
        
        # Highlight last move
        if self.last_move:
            self.draw_move_arrow()
        
        # Highlight selected square
        if self.selected_square is not None:
            self.highlight_square(self.selected_square)
        
        # Highlight valid moves
        for move in self.valid_moves:
            self.highlight_square(move.to_square, color="yellow", alpha=0.3)
    
    def draw_move_arrow(self):
        """Draw arrow for last move."""
        if not self.last_move:
            return
        
        from_sq = self.last_move.from_square
        to_sq = self.last_move.to_square
        
        # Convert to display coordinates
        if self.user_color == chess.WHITE:
            from_row = 7 - chess.square_rank(from_sq)
            from_col = chess.square_file(from_sq)
            to_row = 7 - chess.square_rank(to_sq)
            to_col = chess.square_file(to_sq)
        else:
            from_row = chess.square_rank(from_sq)
            from_col = 7 - chess.square_file(from_sq)
            to_row = chess.square_rank(to_sq)
            to_col = 7 - chess.square_file(to_sq)
        
        from_x = from_col * self.SQUARE_SIZE + self.SQUARE_SIZE // 2
        from_y = from_row * self.SQUARE_SIZE + self.SQUARE_SIZE // 2
        to_x = to_col * self.SQUARE_SIZE + self.SQUARE_SIZE // 2
        to_y = to_row * self.SQUARE_SIZE + self.SQUARE_SIZE // 2
        
        self.canvas.create_line(from_x, from_y, to_x, to_y, fill="blue", width=3, arrow=tk.LAST)
    
    def highlight_square(self, square: chess.Square, color: str = "blue", alpha: float = 0.5):
        """Highlight a square."""
        if self.user_color == chess.WHITE:
            row = 7 - chess.square_rank(square)
            col = chess.square_file(square)
        else:
            row = chess.square_rank(square)
            col = 7 - chess.square_file(square)
        
        x1 = col * self.SQUARE_SIZE
        y1 = row * self.SQUARE_SIZE
        x2 = x1 + self.SQUARE_SIZE
        y2 = y1 + self.SQUARE_SIZE
        
        self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, stipple="gray25", outline="")
    
    def on_color_change(self):
        """Handle color selection change."""
        if self.engine is None:
            messagebox.showinfo("Engine Loading", "Please wait for engine to finish loading.")
            return
        
        self.user_color = chess.WHITE if self.color_var.get() == "white" else chess.BLACK
        self.new_game()
        
        if self.user_color == chess.BLACK:
            self.root.after(500, self.engine_move)
    
    def new_game(self):
        """Start new game."""
        if self.engine is None:
            return
        
        self.board = chess.Board()
        self.engine.set_position()
        self.selected_square = None
        self.valid_moves = []
        self.last_move = None
        self.history_text.delete(1.0, tk.END)
        self.update_board()
        self.update_game_info()
        
        if self.user_color == chess.BLACK:
            self.root.after(500, self.engine_move)
    
    def undo_move(self):
        """Undo last move."""
        if len(self.board.move_stack) == 0:
            return
        
        self.board.pop()
        if len(self.board.move_stack) > 0:
            self.board.pop()
        
        self.engine.set_position(self.board.fen())
        self.selected_square = None
        self.valid_moves = []
        self.update_board()
        self.update_game_info()
    
    def show_hint(self):
        """Show engine's recommended move."""
        if self.engine is None or self.thinking:
            return
        
        if self.board.turn != self.user_color:
            messagebox.showinfo("Hint", "It's not your turn!")
            return
        
        def get_hint():
            self.thinking = True
            self.status_label.config(text="Thinking...", foreground="blue")
            
            move = self.engine.get_best_move(depth=12, time_limit=1.0)
            
            if move:
                from_sq = chess.square_name(move.from_square)
                to_sq = chess.square_name(move.to_square)
                san = self.board.san(move)
                messagebox.showinfo("Hint", f"Hint: {san} ({from_sq} → {to_sq})")
            
            self.thinking = False
            self.status_label.config(text="Engine ready!", foreground="green")
        
        thread = threading.Thread(target=get_hint, daemon=True)
        thread.start()
    
    def on_mouse_press(self, event):
        """Handle mouse button press."""
        if self.engine is None or self.thinking or self.board.turn != self.user_color or self.board.is_game_over():
            return
        
        display_x = event.x // self.SQUARE_SIZE
        display_y = event.y // self.SQUARE_SIZE
        
        if self.user_color == chess.WHITE:
            col = display_x
            row = 7 - display_y
        else:
            col = 7 - display_x
            row = display_y
        
        square = chess.square(col, row)
        piece = self.board.piece_at(square)
        
        if piece and piece.color == self.user_color:
            self.selected_square = square
            self.valid_moves = [m for m in self.board.legal_moves if m.from_square == square]
            self.update_board()
    
    def on_mouse_drag(self, event):
        """Handle mouse drag."""
        if self.selected_square is not None:
            self.dragging = True
            self.drag_x = event.x
            self.drag_y = event.y
    
    def on_mouse_release(self, event):
        """Handle mouse button release."""
        if self.selected_square is None:
            return
        
        display_x = event.x // self.SQUARE_SIZE
        display_y = event.y // self.SQUARE_SIZE
        
        if self.user_color == chess.WHITE:
            col = display_x
            row = 7 - display_y
        else:
            col = 7 - display_x
            row = display_y
        
        to_square = chess.square(col, row)
        move = None
        
        for m in self.valid_moves:
            if m.to_square == to_square:
                move = m
                break
        
        if move:
            self.make_move(move)
        
        self.selected_square = None
        self.valid_moves = []
        self.dragging = False
        self.update_board()
    
    def make_move(self, move: chess.Move):
        """Make a move."""
        if move in self.board.legal_moves:
            self.board.push(move)
            self.engine.make_move(move)
            self.last_move = move
            
            # Add to history
            move_str = move.uci()
            self.history_text.insert(tk.END, f"{len(self.board.move_stack)}. {move_str}\n")
            self.history_text.see(tk.END)
            
            self.update_board()
            self.update_game_info()
            
            # Engine's turn
            if not self.board.is_game_over():
                self.root.after(300, self.engine_move)
    
    def engine_move(self):
        """Get and make engine move."""
        if self.thinking or self.board.is_game_over():
            return
        
        if self.board.turn == self.user_color:
            return
        
        def get_move():
            self.thinking = True
            self.status_label.config(text="Engine thinking...", foreground="blue")
            
            move = self.engine.get_best_move(depth=15, time_limit=2.0)
            
            if move:
                self.root.after(0, lambda: self.make_move(move))
            
            self.thinking = False
            self.status_label.config(text="Engine ready!", foreground="green")
        
        thread = threading.Thread(target=get_move, daemon=True)
        thread.start()
    
    def update_game_info(self):
        """Update game information display."""
        turn = "White" if self.board.turn == chess.WHITE else "Black"
        self.turn_label.config(text=f"Turn: {turn}")
        
        move_count = len(self.board.move_stack)
        self.move_count_label.config(text=f"Move: {move_count}")
        
        # Update trade preference
        self.update_trade_preference(move_count)
        
        # Update evaluation
        if self.engine:
            eval_score = self.engine.get_evaluation()
            # Flip evaluation if black to move
            if self.board.turn == chess.BLACK:
                eval_score = -eval_score
            self.update_evaluation_bar(eval_score)
        
        # Check game over
        if self.board.is_game_over():
            result = self.board.result()
            if result == "1-0":
                messagebox.showinfo("Game Over", "White wins!")
            elif result == "0-1":
                messagebox.showinfo("Game Over", "Black wins!")
            else:
                messagebox.showinfo("Game Over", "Draw!")


def main():
    """Main entry point."""
    root = tk.Tk()
    app = ChessGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
