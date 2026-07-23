"""Abstract Base Class for Snake AI Strategies."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List


class SnakeAI(ABC):
    """Abstract base class defining the interface for Snake AI implementations."""

    @abstractmethod
    def get_next_snake_move(
        self,
        board_state: Dict[str, Any],
        snake_position: List[Dict[str, int]],
        snake_direction: str,
        apple_position: Dict[str, int],
    ) -> str:
        """
        Calculate and return the next move for the snake.

        ARGUMENTS:
        - board_state: dict containing 'width', 'height', and 'grid' 2D array
        - snake_position: list of dicts [{'x': int, 'y': int}, ...], head at index 0
        - snake_direction: string ('UP', 'DOWN', 'LEFT', 'RIGHT')
        - apple_position: dict {'x': int, 'y': int}

        RETURNS:
        - string: 'UP', 'DOWN', 'LEFT', or 'RIGHT'
        """
        pass

    def __call__(
        self,
        board_state: Dict[str, Any],
        snake_position: List[Dict[str, int]],
        snake_direction: str,
        apple_position: Dict[str, int],
    ) -> str:
        """Allows instances to be called directly like functions."""
        return self.get_next_snake_move(board_state, snake_position, snake_direction, apple_position)
