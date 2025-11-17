"""Board representation wrapper around python-chess."""

import chess
from chess import polyglot
from typing import List, Optional


class Board:
    """Minimal wrapper around python-chess Board."""
    
    def __init__(self, fen: Optional[str] = None):
        """Initialize board from FEN or starting position."""
        self._board = chess.Board(fen) if fen else chess.Board()
    
    def copy(self) -> 'Board':
        """Return a shallow copy of the board."""
        return Board(self.fen())
    
    @property
    def board(self) -> chess.Board:
        """Get underlying python-chess board."""
        return self._board
    
    def push(self, move: chess.Move) -> None:
        """Make a move on the board."""
        self._board.push(move)
    
    def pop(self) -> None:
        """Undo the last move."""
        self._board.pop()
    
    def generate_legal_moves(self) -> List[chess.Move]:
        """Generate all legal moves."""
        return list(self._board.legal_moves)
    
    def is_legal(self, move: chess.Move) -> bool:
        """Check if a move is legal."""
        return move in self._board.legal_moves

    def push_null(self) -> None:
        """Play a null move (pass) for search heuristics."""
        self._board.push(chess.Move.null())
    
    def is_check(self) -> bool:
        """Check if current side is in check."""
        return self._board.is_check()
    
    def is_checkmate(self) -> bool:
        """Check if current side is checkmated."""
        return self._board.is_checkmate()
    
    def is_stalemate(self) -> bool:
        """Check if position is stalemate."""
        return self._board.is_stalemate()
    
    def is_draw(self) -> bool:
        """Check if position is a draw."""
        return (self._board.is_stalemate() or 
                self._board.is_insufficient_material() or
                self._board.is_seventyfive_moves() or
                self._board.is_fivefold_repetition() or
                self._board.is_variant_draw())
    
    def is_game_over(self) -> bool:
        """Check if game is over."""
        return self._board.is_game_over()
    
    def turn(self) -> bool:
        """Get current side to move (True=White, False=Black)."""
        return self._board.turn
    
    def fen(self) -> str:
        """Get FEN representation."""
        return self._board.fen()
    
    def piece_at(self, square: chess.Square) -> Optional[chess.Piece]:
        """Get piece at square."""
        return self._board.piece_at(square)
    
    def piece_map(self) -> dict:
        """Get piece map."""
        return self._board.piece_map()
    
    def result(self) -> str:
        """Get game result."""
        return self._board.result()
    
    def move_count(self) -> int:
        """Get fullmove number."""
        return self._board.fullmove_number

    def zobrist_hash(self) -> int:
        """Get Zobrist hash of the current position."""
        try:
            return polyglot.zobrist_hash(self._board)
        except Exception:
            return hash(self.fen())

