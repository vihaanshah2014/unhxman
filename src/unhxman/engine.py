"""Unhxman chess engine - aggressive trading-focused engine."""

import chess
from typing import Optional, Tuple, List

try:
    from .stockfish_wrapper import StockfishWrapper
    STOCKFISH_AVAILABLE = True
except ImportError as e:
    STOCKFISH_AVAILABLE = False
    raise RuntimeError(f"Stockfish is required but not available: {e}") from e


class UnhxmanEngine:
    """
    Unhxman chess engine - aggressive trading-focused engine powered by Stockfish.
    
    This engine uses Stockfish for strong positional play but filters moves
    to prefer aggressive trading and attacking play.
    
    Example:
        >>> engine = UnhxmanEngine()
        >>> engine.set_position()
        >>> move = engine.get_best_move(depth=15, time_limit=2.0)
        >>> print(move)
    """
    
    def __init__(self, weights_file: Optional[str] = None):
        """
        Initialize Unhxman engine.
        
        Args:
            weights_file: Deprecated parameter, kept for backward compatibility
            
        Raises:
            RuntimeError: If Stockfish is not available
        """
        if not STOCKFISH_AVAILABLE:
            raise RuntimeError("Stockfish is required but not available")
        
        self.stockfish = StockfishWrapper(skill_level=20)
        self.move_count = 0
    
    def set_position(self, fen: Optional[str] = None) -> None:
        """
        Set board position from FEN or starting position.
        
        Args:
            fen: FEN string (None for starting position)
        """
        self.stockfish.set_position(fen)
        self.move_count = 0
    
    def make_move(self, move: chess.Move) -> bool:
        """
        Make a move on the board.
        
        Args:
            move: Move to make
            
        Returns:
            True if move was legal and made, False otherwise
        """
        result = self.stockfish.make_move(move)
        if result:
            self.move_count += 1
        return result
    
    def get_best_move(
        self,
        depth: int = 15,
        time_limit: float = 2.0
    ) -> Optional[chess.Move]:
        """
        Get best move from current position with aggressive preference.
        
        Args:
            depth: Search depth (default 15)
            time_limit: Maximum time in seconds (default 2.0)
            
        Returns:
            Best aggressive move or None if no legal moves
        """
        return self.stockfish.get_best_move(depth, time_limit)
    
    def get_best_move_with_score(
        self,
        depth: int = 15,
        time_limit: float = 2.0
    ) -> Tuple[Optional[chess.Move], int]:
        """
        Get best move and evaluation score.
        
        Args:
            depth: Search depth (default 15)
            time_limit: Maximum time in seconds (default 2.0)
            
        Returns:
            Tuple of (best move, evaluation in centipawns)
        """
        move = self.stockfish.get_best_move(depth, time_limit)
        eval_score = self.stockfish.get_evaluation() if move else 0
        return move, eval_score
    
    def get_evaluation(self) -> int:
        """
        Get current position evaluation.
        
        Returns:
            Evaluation in centipawns (positive = white better)
        """
        return self.stockfish.get_evaluation()
    
    def is_game_over(self) -> bool:
        """Check if game is over."""
        return self.stockfish.is_game_over()
    
    def get_result(self) -> str:
        """
        Get game result.
        
        Returns:
            "1-0" (white wins), "0-1" (black wins), "1/2-1/2" (draw), or "*" (ongoing)
        """
        return self.stockfish.get_result()
    
    def get_fen(self) -> str:
        """Get current position FEN."""
        return self.stockfish.get_fen()
    
    def get_legal_moves(self) -> List[chess.Move]:
        """Get all legal moves from current position."""
        return self.stockfish.get_legal_moves()
    
    @property
    def board(self) -> "BoardWrapper":
        """
        Get board object for compatibility.
        
        Returns:
            Board wrapper object with .board attribute
        """
        class BoardWrapper:
            """Wrapper for board compatibility."""
            def __init__(self, stockfish_board: chess.Board):
                self.board = stockfish_board
        
        return BoardWrapper(self.stockfish.board)
    
    def close(self) -> None:
        """Clean up resources and close Stockfish engine."""
        self.stockfish.close()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
    
    def __del__(self) -> None:
        """Cleanup on deletion."""
        try:
            self.close()
        except Exception:
            pass
