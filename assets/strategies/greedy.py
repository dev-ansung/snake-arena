"""Greedy Snake AI Strategy."""

from typing import Any, Dict, List
from snake_arena import SnakeAI


class GreedySnakeAI(SnakeAI):
    """
    Greedy Snake AI strategy moving directly towards apple, avoiding immediate walls/self.
    """

    def get_next_snake_move(
        self,
        board_state: Dict[str, Any],
        snake_position: List[Dict[str, int]],
        snake_direction: str,
        apple_position: Dict[str, int],
    ) -> str:
        width = board_state["width"]
        height = board_state["height"]
        head = snake_position[0]
        body_set = {f"{p['x']},{p['y']}" for p in snake_position[:-1]}

        neighbors = [
            {"dir": "UP", "x": head["x"], "y": head["y"] - 1},
            {"dir": "DOWN", "x": head["x"], "y": head["y"] + 1},
            {"dir": "LEFT", "x": head["x"] - 1, "y": head["y"]},
            {"dir": "RIGHT", "x": head["x"] + 1, "y": head["y"]},
        ]
        safe_moves = [
            n for n in neighbors
            if 0 <= n["x"] < width and 0 <= n["y"] < height and f"{n['x']},{n['y']}" not in body_set
        ]

        if not safe_moves:
            return snake_direction

        if not apple_position:
            return safe_moves[0]["dir"]

        safe_moves.sort(
            key=lambda n: abs(n["x"] - apple_position["x"]) + abs(n["y"] - apple_position["y"])
        )
        return safe_moves[0]["dir"]


def get_next_snake_move(board_state, snake_position, snake_direction, apple_position):
    ai = GreedySnakeAI()
    return ai.get_next_snake_move(board_state, snake_position, snake_direction, apple_position)
