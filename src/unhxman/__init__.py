"""
Unhxman Chess Engine - Aggressive Trading-Focused Engine.

A chess engine that combines Stockfish's strength with aggressive trading preferences.
"""

from .engine import UnhxmanEngine
from .board import Board
from .evaluation import Evaluation
from .stockfish_wrapper import StockfishWrapper

__version__ = "1.0.0"
__all__ = ['UnhxmanEngine', 'Board', 'Evaluation', 'StockfishWrapper']
