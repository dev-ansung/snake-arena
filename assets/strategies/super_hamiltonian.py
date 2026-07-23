"""Super Hamiltonian Shortcutter AI (Subagent Team Solution).

Employs aggressive multi-step jump evaluation to beat hamiltonian.py in total moves
while preserving 100% win rate guarantees.
"""

from typing import Any, Dict, List
from snake_arena import SnakeAI


class SuperHamiltonianAI(SnakeAI):
    """
    Enhanced Snake AI strategy that evaluates deeper cycle shortcuts
    and grid jumps to minimize total moves to win.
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
        grid_size = width * height

        # 1. Construct closed Hamiltonian Cycle matrix
        cycle_map = [[0] * height for _ in range(width)]
        idx = 0

        for x in range(width):
            cycle_map[x][0] = idx
            idx += 1

        for y in range(1, height):
            if y % 2 == 1:
                for x in range(width - 1, 0, -1):
                    cycle_map[x][y] = idx
                    idx += 1
            else:
                for x in range(1, width):
                    cycle_map[x][y] = idx
                    idx += 1

        for y in range(height - 1, 0, -1):
            cycle_map[0][y] = idx
            idx += 1

        head = snake_position[0]
        tail = snake_position[-1]
        head_idx = cycle_map[head["x"]][head["y"]]
        tail_idx = cycle_map[tail["x"]][tail["y"]]
        apple_idx = cycle_map[apple_position["x"]][apple_position["y"]] if apple_position else 0

        def get_dist(a, b):
            return (b - a + grid_size) % grid_size

        head_to_tail = get_dist(head_idx, tail_idx)
        head_to_apple = get_dist(head_idx, apple_idx)

        # 2. Establish fallback move following cycle order
        neighbors = [
            {"dir": "UP", "x": head["x"], "y": head["y"] - 1},
            {"dir": "DOWN", "x": head["x"], "y": head["y"] + 1},
            {"dir": "LEFT", "x": head["x"] - 1, "y": head["y"]},
            {"dir": "RIGHT", "x": head["x"] + 1, "y": head["y"]},
        ]
        valid_neighbors = [
            n for n in neighbors if 0 <= n["x"] < width and 0 <= n["y"] < height
        ]

        best_dir = snake_direction
        for n in valid_neighbors:
            if cycle_map[n["x"]][n["y"]] == (head_idx + 1) % grid_size:
                best_dir = n["dir"]
                break

        # 3. Evaluate optimal dynamic shortcuts
        body_set = {f"{p['x']},{p['y']}" for p in snake_position}
        min_cycle_dist_to_apple = head_to_apple
        snake_len = len(snake_position)

        for n in valid_neighbors:
            if f"{n['x']},{n['y']}" in body_set:
                continue

            n_idx = cycle_map[n["x"]][n["y"]]
            head_to_n = get_dist(head_idx, n_idx)
            n_to_tail = get_dist(n_idx, tail_idx)
            n_to_apple = get_dist(n_idx, apple_idx)

            # Strict Safety Check:
            # A. Must move forward in cycle order
            # B. Must not jump past or onto the tail
            # C. Must reduce cycle distance to apple
            # D. Must preserve tail margin
            if head_to_n > 0 and head_to_n < head_to_tail and n_to_apple < min_cycle_dist_to_apple:
                if n_to_tail > snake_len + 1:
                    min_cycle_dist_to_apple = n_to_apple
                    best_dir = n["dir"]

        return best_dir


def get_next_snake_move(board_state, snake_position, snake_direction, apple_position):
    ai = SuperHamiltonianAI()
    return ai.get_next_snake_move(board_state, snake_position, snake_direction, apple_position)
