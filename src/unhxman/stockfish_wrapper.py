"""Stockfish wrapper with aggressive trading preferences."""

import chess
import chess.engine
from typing import Optional, List, Tuple
import subprocess


class StockfishWrapper:
    """Wrapper around Stockfish that prefers aggressive trading moves."""
    
    PIECE_VALUES = {
        chess.PAWN: 100,
        chess.KNIGHT: 320,
        chess.BISHOP: 330,
        chess.ROOK: 500,
        chess.QUEEN: 900,
        chess.KING: 0
    }
    
    def __init__(self, stockfish_path: Optional[str] = None, skill_level: int = 20):
        """
        Initialize Stockfish wrapper.
        
        Args:
            stockfish_path: Path to stockfish binary (auto-detect if None)
            skill_level: Stockfish skill level (0-20, default 20 = strongest)
            
        Raises:
            RuntimeError: If Stockfish binary cannot be found
        """
        if stockfish_path is None:
            stockfish_path = self._find_stockfish()
        
        self.engine = chess.engine.SimpleEngine.popen_uci(stockfish_path)
        self.skill_level = skill_level
        self.engine.configure({"Skill Level": skill_level, "Threads": 2})
        
        self.board = chess.Board()
        self.move_count = 0
    
    def _find_stockfish(self) -> str:
        """Find stockfish binary in common locations."""
        possible_paths = [
            "/usr/local/bin/stockfish",
            "/usr/bin/stockfish",
            "/opt/homebrew/bin/stockfish",
            "stockfish",
        ]
        
        for path in possible_paths:
            try:
                result = subprocess.run(
                    [path, "--help"],
                    capture_output=True,
                    timeout=1
                )
                if result.returncode == 0:
                    return path
            except (FileNotFoundError, subprocess.TimeoutExpired):
                continue
        
        raise RuntimeError(
            "Stockfish not found. Install with: brew install stockfish"
        )
    
    def set_position(self, fen: Optional[str] = None) -> None:
        """Set board position from FEN or starting position."""
        self.board = chess.Board(fen) if fen else chess.Board()
        self.move_count = 0
    
    def make_move(self, move: chess.Move) -> bool:
        """
        Make a move on the board.
        
        Args:
            move: Move to make
            
        Returns:
            True if move was legal and made, False otherwise
        """
        if move in self.board.legal_moves:
            self.board.push(move)
            self.move_count += 1
            return True
        return False
    
    def get_best_move(
        self,
        depth: int = 13,
        time_limit: float = 1.5
    ) -> Optional[chess.Move]:
        """
        Get best move with aggressive trading preference.
        
        Args:
            depth: Search depth
            time_limit: Time limit in seconds
            
        Returns:
            Best aggressive move or None if game is over
        """
        if self.board.is_game_over():
            return None
        
        top_moves = self._get_top_moves(depth, time_limit, num_moves=5)
        if not top_moves:
            return None
        
        scored_moves = [
            (move, self._evaluate_aggressiveness(move, eval_score), eval_score)
            for move, eval_score in top_moves
        ]
        scored_moves.sort(key=lambda x: x[1], reverse=True)
        
        best_eval = scored_moves[0][2]
        for move, _, eval_score in scored_moves:
            if eval_score < best_eval - 175:
                continue
            return move
        
        return scored_moves[0][0]
    
    def _get_top_moves(
        self,
        depth: int,
        time_limit: float,
        num_moves: int = 5
    ) -> List[Tuple[chess.Move, int]]:
        """Get top N moves from Stockfish with evaluations."""
        try:
            info = self.engine.analyse(
                self.board,
                chess.engine.Limit(depth=depth, time=time_limit),
                multipv=num_moves
            )
            
            moves = []
            for pv_info in info:
                if "pv" not in pv_info or not pv_info["pv"]:
                    continue
                
                move = pv_info["pv"][0]
                score = pv_info.get("score")
                
                if score:
                    pov_score = score.white() if self.board.turn else score.black()
                    if pov_score.is_mate():
                        eval_cp = 10000 if pov_score.mate() > 0 else -10000
                    else:
                        eval_cp = pov_score.score(mate_score=10000)
                else:
                    eval_cp = 0
                
                moves.append((move, eval_cp))
            
            return moves
        except Exception:
            try:
                result = self.engine.play(
                    self.board,
                    chess.engine.Limit(depth=depth, time=time_limit)
                )
                return [(result.move, 0)] if result.move else []
            except Exception:
                return []
    
    def _evaluate_aggressiveness(self, move: chess.Move, eval_score: int) -> float:
        """
        Score move's aggressiveness.
        
        Higher score = more aggressive. Considers checks, captures,
        piece placement, and tactical opportunities.
        """
        score = 0.0
        
        self.board.push(move)
        if self.board.is_check():
            score += 350
            if self.board.is_checkmate():
                score += 10000
        self.board.pop()
        
        if self.board.is_capture(move):
            victim = self.board.piece_at(move.to_square)
            attacker = self.board.piece_at(move.from_square)
            
            if victim and attacker:
                victim_value = self.PIECE_VALUES.get(victim.piece_type, 0)
                attacker_value = self.PIECE_VALUES.get(attacker.piece_type, 0)
                
                if victim_value >= attacker_value:
                    score += 250 + (victim_value - attacker_value) * 0.6
                elif victim_value >= attacker_value - 100:
                    score += 80
                else:
                    score -= 400
        
        enemy_king_sq = self.board.king(not self.board.turn)
        if enemy_king_sq:
            from_dist = chess.square_distance(move.from_square, enemy_king_sq)
            to_dist = chess.square_distance(move.to_square, enemy_king_sq)
            if to_dist < from_dist:
                score += (from_dist - to_dist) * 35
        
        if self.move_count < 15:
            piece = self.board.piece_at(move.from_square)
            if piece and piece.piece_type in (chess.KNIGHT, chess.BISHOP):
                from_rank = chess.square_rank(move.from_square)
                to_rank = chess.square_rank(move.to_square)
                if (self.board.turn == chess.WHITE and to_rank > from_rank) or \
                   (self.board.turn == chess.BLACK and to_rank < from_rank):
                    score += 40
        
        self.board.push(move)
        our_color = not self.board.turn
        for square in chess.SQUARES:
            piece = self.board.piece_at(square)
            if piece and piece.color != our_color:
                if self.board.is_attacked_by(our_color, square):
                    piece_val = self.PIECE_VALUES.get(piece.piece_type, 0)
                    score += piece_val * 0.25
        self.board.pop()
        
        center_squares = [chess.D4, chess.E4, chess.D5, chess.E5]
        if move.to_square in center_squares:
            score += 60
        
        score += eval_score * 0.1
        return score
    
    def get_evaluation(self) -> int:
        """
        Get position evaluation in centipawns.
        
        Returns:
            Evaluation score (positive = white better, negative = black better)
        """
        try:
            info = self.engine.analyse(
                self.board,
                chess.engine.Limit(depth=15, time=0.5)
            )
            score = info.get("score")
            if score:
                pov_score = score.white()
                if pov_score.is_mate():
                    return 10000 if pov_score.mate() > 0 else -10000
                return pov_score.score(mate_score=10000)
            return 0
        except Exception:
            return 0
    
    def is_game_over(self) -> bool:
        """Check if game is over."""
        return self.board.is_game_over()
    
    def get_result(self) -> str:
        """Get game result (1-0, 0-1, 1/2-1/2, or *)."""
        return self.board.result()
    
    def get_fen(self) -> str:
        """Get current position FEN."""
        return self.board.fen()
    
    def get_legal_moves(self) -> List[chess.Move]:
        """Get all legal moves."""
        return list(self.board.legal_moves)
    
    def close(self) -> None:
        """Close Stockfish engine."""
        try:
            self.engine.quit()
        except Exception:
            pass
    
    def __del__(self) -> None:
        """Cleanup on deletion."""
        self.close()
