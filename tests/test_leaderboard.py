"""Tests for automated leaderboard benchmark generator."""

import os
import tempfile
from snake_arena.leaderboard import LeaderboardManager
from snake_arena.arena import load_ai_function


def test_leaderboard_manager_benchmark():
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as data_tmp:
        data_path = data_tmp.name
    with tempfile.NamedTemporaryFile(suffix=".md", delete=False) as md_tmp:
        md_path = md_tmp.name

    try:
        manager = LeaderboardManager(data_file=data_path)
        ai_func = load_ai_function("assets/strategies/hamiltonian.py")
        res = manager.benchmark_ai(ai_func, grid_sizes=[4], num_runs=2)
        assert "results" in res
        assert "4x4" in res["results"]
        assert res["results"]["4x4"]["win_rate"] == "100%"

        manager.generate_markdown(markdown_path=md_path)
        assert os.path.exists(md_path)
        with open(md_path, "r", encoding="utf-8") as f:
            content = f.read()
            assert "AUTO-GENERATED FILE" in content
    finally:
        if os.path.exists(data_path):
            os.remove(data_path)
        if os.path.exists(md_path):
            os.remove(md_path)
