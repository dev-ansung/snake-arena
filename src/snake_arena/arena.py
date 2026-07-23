"""Snake Game Arena Engine & CLI"""

import argparse
import importlib.util
import os
import random
import sys
from typing import Callable, Dict, List, Optional, Tuple
from snake_arena.snake_ai import SnakeAI

DIRECTION_VECTORS = {
    "UP": (0, -1),
    "DOWN": (0, 1),
    "LEFT": (-1, 0),
    "RIGHT": (1, 0),
}

OPPOSITE_DIRECTIONS = {
    "UP": "DOWN",
    "DOWN": "UP",
    "LEFT": "RIGHT",
    "RIGHT": "LEFT",
}


def load_ai_function(ai_script_path: str) -> Callable:
    """Dynamically loads the AI strategy class or function from a Python file."""
    target_path = ai_script_path
    if not os.path.exists(target_path):
        # Search inside assets/strategies/
        candidate_paths = [
            os.path.join("assets", "strategies", os.path.basename(ai_script_path)),
            os.path.join("assets", "strategies", os.path.basename(ai_script_path) + ".py"),
        ]
        found = False
        for p in candidate_paths:
            if os.path.exists(p):
                target_path = p
                found = True
                break
        if not found:
            raise FileNotFoundError(
                f"AI script not found at path '{ai_script_path}' or inside 'assets/strategies/'"
            )

    abs_path = os.path.abspath(target_path)
    module_name = os.path.splitext(os.path.basename(target_path))[0]
    spec = importlib.util.spec_from_file_location(module_name, abs_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load module spec for '{target_path}'")

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)

    # 1. Check for explicit function entrypoints first
    for func_name in ["get_next_snake_move", "getNextSnakeMove", "get_move", "choose_move"]:
        if hasattr(module, func_name) and callable(getattr(module, func_name)):
            return getattr(module, func_name)

    # 2. Search for concrete SnakeAI subclass defined within the module
    for name in dir(module):
        obj = getattr(module, name)
        if isinstance(obj, type) and issubclass(obj, SnakeAI) and obj is not SnakeAI:
            if getattr(obj, "__module__", None) == module_name:
                instance = obj()
                return instance.get_next_snake_move

    raise AttributeError(
        f"AI script '{ai_script_path}' must define a SnakeAI subclass or one of: "
        "get_next_snake_move, getNextSnakeMove, get_move"
    )


class SnakeArena:
    """Snake game engine and logging coordinator."""

    def __init__(
        self,
        grid_size: int = 8,
        seed: Optional[int] = None,
        max_moves: Optional[int] = None,
    ):
        self.grid_size = grid_size
        self.max_moves = max_moves or (grid_size * grid_size * 50)
        if seed is not None:
            random.seed(seed)

        self.snake: List[Dict[str, int]] = [
            {"x": 2, "y": 0},
            {"x": 1, "y": 0},
            {"x": 0, "y": 0},
        ]
        self.direction = "RIGHT"
        self.food = self._spawn_food()
        self.move_count = 0
        self.game_over = False
        self.won = False
        self.crash_reason: Optional[str] = None

    def _spawn_food(self) -> Optional[Dict[str, int]]:
        occupied = {(segment["x"], segment["y"]) for segment in self.snake}
        empty_cells = [
            {"x": x, "y": y}
            for x in range(self.grid_size)
            for y in range(self.grid_size)
            if (x, y) not in occupied
        ]
        if not empty_cells:
            return None
        return random.choice(empty_cells)

    def get_board_state(self) -> Dict:
        """Returns board state structure for AI consumption."""
        grid = [[0] * self.grid_size for _ in range(self.grid_size)]
        for segment in self.snake:
            grid[segment["y"]][segment["x"]] = 1
        if self.food:
            grid[self.food["y"]][self.food["x"]] = 2

        return {
            "width": self.grid_size,
            "height": self.grid_size,
            "grid": grid,
        }

    def step(self, chosen_direction: str) -> Tuple[bool, str]:
        """
        Executes one game tick with chosen_direction.
        Returns (is_game_over, status_description).
        """
        if self.game_over:
            return True, self.crash_reason or "Game already finished"

        self.move_count += 1

        if chosen_direction in DIRECTION_VECTORS:
            if chosen_direction != OPPOSITE_DIRECTIONS.get(self.direction):
                self.direction = chosen_direction

        dx, dy = DIRECTION_VECTORS[self.direction]
        head = self.snake[0]
        new_head = {"x": head["x"] + dx, "y": head["y"] + dy}

        # Out of bounds check
        if not (0 <= new_head["x"] < self.grid_size and 0 <= new_head["y"] < self.grid_size):
            self.game_over = True
            self.won = False
            self.crash_reason = f"hit wall at ({new_head['x']}, {new_head['y']})"
            return True, f"CRASH: {self.crash_reason}"

        # Food check
        ate_food = (self.food is not None) and (
            new_head["x"] == self.food["x"] and new_head["y"] == self.food["y"]
        )

        # Self collision check
        body_to_check = self.snake if ate_food else self.snake[:-1]
        if any(seg["x"] == new_head["x"] and seg["y"] == new_head["y"] for seg in body_to_check):
            self.game_over = True
            self.won = False
            self.crash_reason = f"self collision at ({new_head['x']}, {new_head['y']})"
            return True, f"CRASH: {self.crash_reason}"

        # Move snake
        self.snake.insert(0, new_head)
        if ate_food:
            self.food = self._spawn_food()
            if self.food is None or len(self.snake) == self.grid_size * self.grid_size:
                self.game_over = True
                self.won = True
                return True, "VICTORY: Snake filled the entire grid!"
            status = f"ATE_FOOD: Snake length is now {len(self.snake)}"
        else:
            self.snake.pop()
            status = f"MOVED: Head now at ({new_head['x']}, {new_head['y']})"

        # Max moves limit check
        if self.move_count >= self.max_moves and not self.game_over:
            self.game_over = True
            self.won = False
            self.crash_reason = f"exceeded maximum allowed moves limit ({self.max_moves})"
            return True, f"CRASH: {self.crash_reason}"

        return False, status

    def run_game(
        self, ai_func: Callable, log_filepath: str = "snake_arena.log"
    ) -> Tuple[bool, int, str]:
        """Runs game loop until completion while writing state logs."""
        with open(log_filepath, "w", encoding="utf-8") as log_file:
            log_file.write("=== Snake Arena Game Log ===\n")
            log_file.write(f"Grid Size: {self.grid_size}x{self.grid_size}\n")
            log_file.write(f"Initial Snake: {self.snake}\n")
            log_file.write(f"Initial Food: {self.food}\n\n")

            while not self.game_over:
                board_state = self.get_board_state()
                snake_copy = [dict(p) for p in self.snake]
                food_copy = dict(self.food) if self.food else None

                try:
                    decision = ai_func(board_state, snake_copy, self.direction, food_copy)
                except Exception as e:
                    self.game_over = True
                    self.won = False
                    self.crash_reason = f"AI script raised exception: {e}"
                    status_desc = f"CRASH: {self.crash_reason}"
                    log_file.write(f"Turn {self.move_count + 1}: AI Error -> {e}\n")
                    break

                done, status_desc = self.step(decision)

                log_file.write(
                    f"Turn {self.move_count:4d} | AI Decision: {decision:5s} | "
                    f"Head: ({self.snake[0]['x']}, {self.snake[0]['y']}) | "
                    f"Length: {len(self.snake):2d} | Food: {self.food} | Status: {status_desc}\n"
                )

            outcome_str = (
                f"victory in {self.move_count} moves"
                if self.won
                else f"crash in {self.move_count} moves ({self.crash_reason})"
            )
            log_file.write(f"\nFinal Outcome: {outcome_str}\n")

        return self.won, self.move_count, outcome_str


def main():
    parser = argparse.ArgumentParser(description="Snake Game Arena CLI")
    parser.add_argument("ai_script", help="Path to Python AI script (e.g. ai.py)")
    parser.add_argument(
        "--grid_size",
        type=int,
        default=8,
        help="Grid size for N x N arena (default: 8)",
    )
    parser.add_argument(
        "--log_file",
        type=str,
        default="snake_arena.log",
        help="Output log file path (default: snake_arena.log)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for food generation (optional)",
    )
    parser.add_argument(
        "--benchmark",
        action="store_true",
        help="Run multi-seed benchmark and automatically update LEADERBOARD.md",
    )

    args = parser.parse_args()

    if args.benchmark:
        from snake_arena.leaderboard import LeaderboardManager
        manager = LeaderboardManager()
        print(f"Benchmarking '{args.ai_script}' across seeds...")
        manager.benchmark_ai(args.ai_script, grid_sizes=[8, 10], num_runs=10)
        manager.generate_markdown()
        print("Updated LEADERBOARD.md successfully!")
        sys.exit(0)

    ai_func = load_ai_function(args.ai_script)
    arena = SnakeArena(grid_size=args.grid_size, seed=args.seed)
    won, move_count, outcome_msg = arena.run_game(ai_func, log_filepath=args.log_file)

    print(outcome_msg)
    sys.exit(0 if won else 1)


if __name__ == "__main__":
    main()
