"""Snake Arena Package Initialization"""

from snake_arena.snake_ai import SnakeAI
from snake_arena.arena import SnakeArena, load_ai_function, main

__all__ = [
    "SnakeAI",
    "SnakeArena",
    "load_ai_function",
    "main",
]
