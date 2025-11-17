"""Position evaluation with data-driven aggressive features."""

import chess
from typing import Dict, List, Optional, Tuple
import json
from pathlib import Path
from .board import Board


class Evaluation:
    """Position evaluation function with rich aggressive features."""
    
    PIECE_VALUES = {
        chess.PAWN: 100,
        chess.KNIGHT: 320,
        chess.BISHOP: 330,
        chess.ROOK: 500,
        chess.QUEEN: 900,
        chess.KING: 0
    }
    
    FEATURE_ORDER: List[str] = [
        'material',
        'piece_square_mid',
        'piece_square_end',
        'king_safety',
        'king_attack_pressure',
        'mobility',
        'center_control',
        'space',
        'development',
        'passed_pawns',
        'rook_on_seventh',
        'initiative',
        'trade_preference',
        'attacking_pieces'
    ]
    
    PAWN_TABLE = [
        0,  0,  0,  0,  0,  0,  0,  0,
        50, 50, 50, 50, 50, 50, 50, 50,
        10, 10, 20, 30, 30, 20, 10, 10,
        5,  5, 10, 25, 25, 10,  5,  5,
        0,  0,  0, 20, 20,  0,  0,  0,
        5, -5,-10,  0,  0,-10, -5,  5,
        5, 10, 10,-20,-20, 10, 10,  5,
        0,  0,  0,  0,  0,  0,  0,  0
    ]
    
    KNIGHT_TABLE = [
        -50,-40,-30,-30,-30,-30,-40,-50,
        -40,-20,  0,  5,  5,  0,-20,-40,
        -30,  0, 10, 15, 15, 10,  0,-30,
        -30,  5, 15, 25, 25, 15,  5,-30,
        -30,  0, 15, 25, 25, 15,  0,-30,
        -30,  5, 10, 15, 15, 10,  5,-30,
        -40,-20,  0,  5,  5,  0,-20,-40,
        -50,-40,-20,-20,-20,-20,-40,-50
    ]
    
    BISHOP_TABLE = [
        -20,-10,-10,-10,-10,-10,-10,-20,
        -10,  0,  0,  0,  0,  0,  0,-10,
        -10,  0,  5, 10, 10,  5,  0,-10,
        -10,  5,  5, 10, 10,  5,  5,-10,
        -10,  0, 10, 10, 10, 10,  0,-10,
        -10, 10, 10, 10, 10, 10, 10,-10,
        -10,  5,  0,  0,  0,  0,  5,-10,
        -20,-10,-10,-10,-10,-10,-10,-20
    ]
    
    ROOK_TABLE = [
        0,  0,  0,  0,  0,  0,  0,  0,
        5, 10, 10, 10, 10, 10, 10,  5,
        -5,  0,  0,  0,  0,  0,  0, -5,
        -5,  0,  0,  0,  0,  0,  0, -5,
        -5,  0,  0,  0,  0,  0,  0, -5,
        -5,  0,  0,  0,  0,  0,  0, -5,
        -5,  0,  0,  0,  0,  0,  0, -5,
        0,  0,  0,  5,  5,  0,  0,  0
    ]
    
    QUEEN_TABLE = [
        -20,-10,-10, -5, -5,-10,-10,-20,
        -10,  0,  0,  0,  0,  0,  0,-10,
        -10,  0,  5,  5,  5,  5,  0,-10,
        -5,  0,  5,  5,  5,  5,  0, -5,
        0,  0,  5,  5,  5,  5,  0, -5,
        -10,  5,  5,  5,  5,  5,  0,-10,
        -10,  0,  5,  0,  0,  0,  0,-10,
        -20,-10,-10, -5, -5,-10,-10,-20
    ]
    
    KING_MIDDLEGAME_TABLE = [
        -30,-40,-40,-50,-50,-40,-40,-30,
        -30,-40,-40,-50,-50,-40,-40,-30,
        -30,-40,-40,-50,-50,-40,-40,-30,
        -30,-40,-40,-50,-50,-40,-40,-30,
        -20,-30,-30,-40,-40,-30,-30,-20,
        -10,-20,-20,-20,-20,-20,-20,-10,
        20, 20,  0,  0,  0,  0, 20, 20,
        20, 30, 10,  0,  0, 10, 30, 20
    ]
    
    KING_ENDGAME_TABLE = [
        -50,-40,-30,-20,-20,-30,-40,-50,
        -30,-20,-10,  0,  0,-10,-20,-30,
        -30,-10, 20, 30, 30, 20,-10,-30,
        -30,-10, 30, 40, 40, 30,-10,-30,
        -30,-10, 30, 40, 40, 30,-10,-30,
        -30,-10, 20, 30, 30, 20,-10,-30,
        -30,-30,  0,  0,  0,  0,-30,-30,
        -50,-30,-30,-30,-30,-30,-30,-50
    ]
    
    MAX_PHASE = 24  # For tapered evaluation
    
    def __init__(self, weights: Optional[Dict[str, float]] = None):
        self.weights = weights if weights else self._default_weights()
        self._eval_cache: Dict[Tuple[str, int], int] = {}
    
    def _default_weights(self) -> Dict[str, float]:
        return {
            'material': 0.95,
            'piece_square_mid': 1.0,
            'piece_square_end': 1.0,
            'king_safety': 0.7,
            'king_attack_pressure': 1.8,
            'mobility': 1.4,
            'center_control': 1.3,
            'space': 1.2,
            'development': 1.5,
            'passed_pawns': 1.1,
            'rook_on_seventh': 1.0,
            'initiative': 1.6,
            'trade_preference': 0.6,
            'piece_safety': 0.5,
            'attacking_pieces': 1.4
        }
    
    @classmethod
    def load_weights(cls, filepath: str) -> 'Evaluation':
        with open(filepath, 'r') as f:
            weights = json.load(f)
        return cls(weights)
    
    def evaluate(self, board: Board, move_count: int = 0) -> int:
        if board.is_checkmate():
            return -10000 if board.turn() else 10000
        
        if board.is_stalemate() or board.is_draw():
            return 0
        
        fen = board.fen()
        cache_key = (fen, move_count)
        if cache_key in self._eval_cache:
            return self._eval_cache[cache_key]
        
        features = self._compute_features(board, move_count)
        score = 0.0
        for name in self.FEATURE_ORDER:
            weight = self.weights.get(name, 1.0)
            score += features[name] * weight
        
        if not board.turn():
            score = -score
        
        score = int(score)
        self._eval_cache[cache_key] = score
        if len(self._eval_cache) > 15000:
            self._eval_cache.clear()
        return score
    
    def compute_feature_vector(self, board: Board, move_count: int = 0) -> List[float]:
        features = self._compute_features(board, move_count)
        return [features[name] for name in self.FEATURE_ORDER]
    
    def compute_feature_dict(self, board: Board, move_count: int = 0) -> Dict[str, float]:
        return self._compute_features(board, move_count)
    
    def _compute_features(self, board: Board, move_count: int) -> Dict[str, float]:
        material_score = self._evaluate_material(board)
        ps_mid, ps_end = self._evaluate_piece_squares_split(board)
        features = {
            'material': material_score,
            'piece_square_mid': ps_mid,
            'piece_square_end': ps_end,
            'king_safety': self._evaluate_king_safety(board),
            'king_attack_pressure': self._king_attack_pressure(board),
            'mobility': self._evaluate_mobility(board),
            'center_control': self._evaluate_center_control(board),
            'space': self._space_advantage(board),
            'development': self._evaluate_development(board),
            'passed_pawns': self._passed_pawn_score(board),
            'rook_on_seventh': self._rook_on_seventh(board),
            'initiative': self._initiative(board),
            'trade_preference': self._trade_bonus(board, material_score, move_count),
            'piece_safety': self._piece_safety(board),
            'attacking_pieces': self._attacking_pieces_near_king(board)
        }
        return features
    
    def _evaluate_material(self, board: Board) -> int:
        score = 0
        for _, piece in board.piece_map().items():
            value = self.PIECE_VALUES[piece.piece_type]
            score += value if piece.color == chess.WHITE else -value
        return score
    
    def _evaluate_piece_squares_split(self, board: Board) -> Tuple[int, int]:
        mid_score = 0
        end_score = 0
        for square, piece in board.piece_map().items():
            sq_idx = square if piece.color == chess.WHITE else 63 - square
            if piece.piece_type == chess.PAWN:
                val = self.PAWN_TABLE[sq_idx]
                mid_score += val if piece.color == chess.WHITE else -val
                end_score += val if piece.color == chess.WHITE else -val
            elif piece.piece_type == chess.KNIGHT:
                val = self.KNIGHT_TABLE[sq_idx]
                mid_score += val if piece.color == chess.WHITE else -val
                end_score += val if piece.color == chess.WHITE else -val
            elif piece.piece_type == chess.BISHOP:
                val = self.BISHOP_TABLE[sq_idx]
                mid_score += val if piece.color == chess.WHITE else -val
                end_score += val if piece.color == chess.WHITE else -val
            elif piece.piece_type == chess.ROOK:
                val = self.ROOK_TABLE[sq_idx]
                mid_score += val if piece.color == chess.WHITE else -val
                end_score += val if piece.color == chess.WHITE else -val
            elif piece.piece_type == chess.QUEEN:
                val = self.QUEEN_TABLE[sq_idx]
                mid_score += val if piece.color == chess.WHITE else -val
                end_score += val if piece.color == chess.WHITE else -val
            elif piece.piece_type == chess.KING:
                mid_val = self.KING_MIDDLEGAME_TABLE[sq_idx]
                end_val = self.KING_ENDGAME_TABLE[sq_idx]
                if piece.color == chess.WHITE:
                    mid_score += mid_val
                    end_score += end_val
                else:
                    mid_score -= mid_val
                    end_score -= end_val
        return mid_score, end_score
    
    def _evaluate_king_safety(self, board: Board) -> int:
        score = 0
        if board.is_check():
            score -= 150 if board.turn() == chess.WHITE else -150
        
        for color in (chess.WHITE, chess.BLACK):
            king_square = board.board.king(color)
            if king_square is None:
                continue
            rank = chess.square_rank(king_square)
            file = chess.square_file(king_square)
            castle_bonus = 0
            if color == chess.WHITE:
                if rank == 0 and file in (6, 2):
                    castle_bonus += 40
                elif rank == 0 and file == 4:
                    castle_bonus -= 20
                score += castle_bonus
            else:
                if rank == 7 and file in (6, 2):
                    score -= 40
                elif rank == 7 and file == 4:
                    score += 20
        
        return score
    
    def _king_attack_pressure(self, board: Board) -> int:
        score = 0
        for color in (chess.WHITE, chess.BLACK):
            king_square = board.board.king(not color)
            if king_square is None:
                continue
            ring_squares = chess.SquareSet(chess.BB_KING_ATTACKS[king_square])
            pressure = 0
            for sq in ring_squares:
                attackers = len(board.board.attackers(color, sq))
                defenders = len(board.board.attackers(not color, sq))
                pressure += (attackers * 2) - defenders
            
            pawn_shield = self._evaluate_pawn_shield(board, king_square, not color)
            weakness_bonus = max(0, 50 - pawn_shield)
            
            if color == chess.WHITE:
                score += pressure * 8 + weakness_bonus
            else:
                score -= pressure * 8 + weakness_bonus
        return score
    
    def _evaluate_pawn_shield(self, board: Board, king_square: chess.Square, king_color: chess.Color) -> int:
        """Evaluate pawn shield strength (lower = weaker = more attackable)."""
        shield_score = 0
        king_file = chess.square_file(king_square)
        king_rank = chess.square_rank(king_square)
        
        files_to_check = [king_file - 1, king_file, king_file + 1]
        direction = 1 if king_color == chess.WHITE else -1
        
        for f in files_to_check:
            if f < 0 or f > 7:
                continue
            for r_offset in [1, 2]:
                r = king_rank + (direction * r_offset)
                if 0 <= r <= 7:
                    sq = chess.square(f, r)
                    piece = board.board.piece_at(sq)
                    if piece and piece.piece_type == chess.PAWN and piece.color == king_color:
                        shield_score += 20 if r_offset == 1 else 10
        
        return shield_score
    
    def _evaluate_mobility(self, board: Board) -> int:
        moves = board.generate_legal_moves()
        side_score = len(moves) * 2
        side_attacks = sum(
            (5 if board.board.is_capture(m) else 0) + (8 if board.board.gives_check(m) else 0)
            for m in moves
        )
        opponent_score = 0
        opponent_attacks = 0
        board.push_null()
        try:
            opp_moves = board.generate_legal_moves()
            opponent_score = len(opp_moves) * 2
            opponent_attacks = sum(
                (5 if board.board.is_capture(m) else 0) + (8 if board.board.gives_check(m) else 0)
                for m in opp_moves
            )
        finally:
            board.pop()
        return (side_score + side_attacks) - (opponent_score + opponent_attacks)
    
    def _evaluate_center_control(self, board: Board) -> int:
        center_squares = [chess.D4, chess.E4, chess.D5, chess.E5]
        score = 0
        for sq in center_squares:
            white = len(board.board.attackers(chess.WHITE, sq))
            black = len(board.board.attackers(chess.BLACK, sq))
            score += (white - black) * 6
        return score
    
    def _space_advantage(self, board: Board) -> int:
        white_space = 0
        black_space = 0
        for sq in chess.SQUARES:
            rank = chess.square_rank(sq)
            if rank >= 4:
                if board.board.is_attacked_by(chess.WHITE, sq):
                    white_space += 1
            if rank <= 3:
                if board.board.is_attacked_by(chess.BLACK, sq):
                    black_space += 1
        return (white_space - black_space) * 3
    
    def _evaluate_development(self, board: Board) -> int:
        score = 0
        for square, piece in board.piece_map().items():
            rank = chess.square_rank(square)
            file = chess.square_file(square)
            if piece.piece_type in (chess.KNIGHT, chess.BISHOP):
                if piece.color == chess.WHITE:
                    if rank == 0:
                        score -= 35
                    elif rank >= 2:
                        score += 10
                else:
                    if rank == 7:
                        score += 35
                    elif rank <= 5:
                        score -= 10
            if piece.piece_type == chess.ROOK:
                if piece.color == chess.WHITE:
                    if rank == 0 and file in (0, 7):
                        score -= 25
                    elif rank >= 5:
                        score += 20
                else:
                    if rank == 7 and file in (0, 7):
                        score += 25
                    elif rank <= 2:
                        score -= 20
        return score
    
    def _passed_pawn_score(self, board: Board) -> int:
        score = 0
        for color in (chess.WHITE, chess.BLACK):
            pawns = board.board.pieces(chess.PAWN, color)
            for pawn in pawns:
                if self._is_passed_pawn(board, pawn, color):
                    rank = chess.square_rank(pawn)
                    bonus = 15 + (rank * 5 if color == chess.WHITE else (7 - rank) * 5)
                    score += bonus if color == chess.WHITE else -bonus
        return score
    
    def _is_passed_pawn(self, board: Board, square: chess.Square, color: chess.Color) -> bool:
        file = chess.square_file(square)
        rank = chess.square_rank(square)
        direction = 1 if color == chess.WHITE else -1
        enemy_color = not color
        for f in (file - 1, file, file + 1):
            if f < 0 or f > 7:
                continue
            r = rank + direction
            while 0 <= r <= 7:
                target = chess.square(f, r)
                piece = board.piece_at(target)
                if piece and piece.piece_type == chess.PAWN and piece.color == enemy_color:
                    return False
                r += direction
        return True
    
    def _rook_on_seventh(self, board: Board) -> int:
        score = 0
        for square, piece in board.piece_map().items():
            if piece.piece_type != chess.ROOK:
                continue
            rank = chess.square_rank(square)
            if piece.color == chess.WHITE and rank == 6:
                score += 25
            elif piece.color == chess.BLACK and rank == 1:
                score -= 25
        return score
    
    def _initiative(self, board: Board) -> int:
        white_pressure = 0
        black_pressure = 0
        for square, piece in board.piece_map().items():
            attackers_white = board.board.is_attacked_by(chess.WHITE, square)
            attackers_black = board.board.is_attacked_by(chess.BLACK, square)
            if piece.color == chess.BLACK and attackers_white:
                white_pressure += 1
            if piece.color == chess.WHITE and attackers_black:
                black_pressure += 1
        return (white_pressure - black_pressure) * 12
    
    def _trade_bonus(self, board: Board, material_score: int, move_count: int) -> float:
        if not self._should_prefer_trade(board, material_score, move_count):
            return 0.0
        gradient = max(0.0, 1.0 - (move_count / 80.0))
        bonus = 60 * gradient
        return bonus if board.turn() else -bonus
    
    def _should_prefer_trade(self, board: Board, material_score: int, move_count: int) -> bool:
        is_white_turn = board.turn()
        if (is_white_turn and material_score < -150) or (not is_white_turn and material_score > 150):
            return False
        if move_count >= 80:
            return False
        if is_white_turn and material_score < 0:
            return False
        if not is_white_turn and material_score > 0:
            return False
        return True

    def _piece_safety(self, board: Board) -> int:
        score = 0
        for square, piece in board.piece_map().items():
            attackers = list(board.board.attackers(not piece.color, square))
            if not attackers:
                continue
            defenders = list(board.board.attackers(piece.color, square))
            value = self.PIECE_VALUES.get(piece.piece_type, 0)
            if not defenders:
                penalty = value // 3 if piece.piece_type in (chess.KNIGHT, chess.BISHOP) else value // 2
                score += -penalty if piece.color == chess.WHITE else penalty
            elif len(attackers) > len(defenders):
                score += -(value // 3) if piece.color == chess.WHITE else (value // 3)
        return score
    
    def _attacking_pieces_near_king(self, board: Board) -> int:
        """Reward pieces attacking near enemy king."""
        score = 0
        for color in (chess.WHITE, chess.BLACK):
            enemy_king = board.board.king(not color)
            if enemy_king is None:
                continue
            
            king_zone = chess.SquareSet(chess.BB_KING_ATTACKS[enemy_king])
            for sq in king_zone:
                king_zone |= chess.SquareSet(chess.BB_KING_ATTACKS[sq])
            
            our_pieces = board.board.pieces(chess.KNIGHT, color) | \
                        board.board.pieces(chess.BISHOP, color) | \
                        board.board.pieces(chess.ROOK, color) | \
                        board.board.pieces(chess.QUEEN, color)
            
            attacking_count = 0
            for piece_sq in our_pieces:
                attacks = board.board.attacks(piece_sq)
                if attacks & king_zone:
                    attacking_count += 1
                    piece = board.board.piece_at(piece_sq)
                    if piece:
                        if piece.piece_type == chess.QUEEN:
                            attacking_count += 2
                        elif piece.piece_type == chess.ROOK:
                            attacking_count += 1
            
            if color == chess.WHITE:
                score += attacking_count * 15
            else:
                score -= attacking_count * 15
        
        return score

