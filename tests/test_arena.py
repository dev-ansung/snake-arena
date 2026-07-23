"""E2E Test Suite for Snake Game Arena"""

import os
import subprocess
import tempfile
from snake_arena.arena import SnakeArena, load_ai_function
from snake_arena.snake_ai import SnakeAI


def test_snake_ai_polymorphic_interface():
    ai_h = load_ai_function("assets/strategies/hamiltonian.py")
    ai_g = load_ai_function("assets/strategies/greedy.py")

    assert callable(ai_h)
    assert callable(ai_g)

    board_state = {
        "width": 8,
        "height": 8,
        "grid": [[0] * 8 for _ in range(8)],
    }
    snake_position = [{"x": 2, "y": 0}, {"x": 1, "y": 0}, {"x": 0, "y": 0}]
    apple_position = {"x": 5, "y": 0}

    move_h = ai_h(board_state, snake_position, "RIGHT", apple_position)
    move_g = ai_g(board_state, snake_position, "RIGHT", apple_position)

    assert move_h in ["UP", "DOWN", "LEFT", "RIGHT"]
    assert move_g in ["UP", "DOWN", "LEFT", "RIGHT"]


def test_arena_game_loop_victory():
    arena = SnakeArena(grid_size=4, seed=42)
    ai_func = load_ai_function("assets/strategies/hamiltonian.py")
    with tempfile.NamedTemporaryFile(suffix=".log", delete=False) as tmp:
        log_path = tmp.name

    try:
        won, move_count, outcome_msg = arena.run_game(ai_func, log_filepath=log_path)
        assert won is True
        assert "victory in" in outcome_msg
        assert os.path.exists(log_path)
        with open(log_path, "r", encoding="utf-8") as f:
            content = f.read()
            assert "=== Snake Arena Game Log ===" in content
            assert "Final Outcome: victory in" in content
    finally:
        if os.path.exists(log_path):
            os.remove(log_path)


def test_arena_wall_crash():
    class WallCrashAI(SnakeAI):
        def get_next_snake_move(self, board_state, snake_position, snake_direction, apple_position):
            return "UP"

    arena = SnakeArena(grid_size=8, seed=1)
    with tempfile.NamedTemporaryFile(suffix=".log", delete=False) as tmp:
        log_path = tmp.name

    try:
        won, move_count, outcome_msg = arena.run_game(WallCrashAI(), log_filepath=log_path)
        assert won is False
        assert "crash in 1 moves" in outcome_msg
        assert "hit wall at (2, -1)" in outcome_msg
    finally:
        if os.path.exists(log_path):
            os.remove(log_path)


def test_load_ai_function_polymorphic_class():
    with tempfile.NamedTemporaryFile(suffix=".py", mode="w", delete=False) as tmp:
        tmp.write(
            "from snake_arena.snake_ai import SnakeAI\n"
            "class MyTestAI(SnakeAI):\n"
            "    def get_next_snake_move(self, board, snake, dir, apple):\n"
            "        return 'RIGHT'\n"
        )
        tmp_path = tmp.name

    try:
        ai_func = load_ai_function(tmp_path)
        assert callable(ai_func)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def test_cli_e2e_run():
    log_file = "test_cli_arena.log"
    cwd = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    full_log_path = os.path.join(cwd, log_file)
    if os.path.exists(full_log_path):
        os.remove(full_log_path)

    cmd = ["uv", "run", "arena", "hamiltonian.py", "--grid_size", "8", "--log_file", log_file]
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)

    assert result.returncode == 0, f"CLI execution failed with stdout: {result.stdout}\nstderr: {result.stderr}"
    assert "victory in" in result.stdout
    assert os.path.exists(full_log_path)

    if os.path.exists(full_log_path):
        os.remove(full_log_path)
