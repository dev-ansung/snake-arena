from typing import Any, Dict, List, Optional, Tuple
from collections import deque
from snake_arena import SnakeAI

Cell = Tuple[int, int]

# Screen-style coords: grid[y][x], y increases downward.
DIRECTIONS = {
    "UP": (0, -1),
    "DOWN": (0, 1),
    "LEFT": (-1, 0),
    "RIGHT": (1, 0),
}
NEIGH = ((0, -1), (0, 1), (-1, 0), (1, 0))


class HamiltonHunter(SnakeAI):
    """
    Hamiltonian-cycle Snake AI with greedy shortcuts.

    - Even-dimension boards: follows a guaranteed-safe Hamiltonian cycle,
      taking apple-ward shortcuts whenever it's provably safe.
    - Odd x Odd boards (no Hamiltonian cycle exists): falls back to
      BFS-to-apple with a tail-reachability safety check + flood-fill survival.
    """

    # ------------------------------------------------------------------ #
    # Entry point
    # ------------------------------------------------------------------ #
    def get_next_snake_move(
        self,
        board_state: Dict[str, Any],
        snake_position: List[Dict[str, int]],
        snake_direction: str,
        apple_position: Optional[Dict[str, int]],
    ) -> str:
        W = board_state["width"]
        H = board_state["height"]

        body: List[Cell] = [(p["x"], p["y"]) for p in snake_position]
        apple: Optional[Cell] = (
            (apple_position["x"], apple_position["y"]) if apple_position else None
        )

        cyc, order_list = self._get_cycle(W, H)
        if cyc is not None:
            return self._hamilton_move(W, H, body, apple, cyc, order_list)
        return self._fallback_move(W, H, body, apple, snake_direction)

    # ------------------------------------------------------------------ #
    # Hamiltonian cycle construction (cached per board size)
    # ------------------------------------------------------------------ #
    def _get_cycle(self, W: int, H: int):
        if not hasattr(self, "_cache"):
            self._cache: Dict[Tuple[int, int], Any] = {}
        key = (W, H)
        if key not in self._cache:
            cyc = self._build_cycle(W, H)
            order_list = None
            if cyc is not None:
                order_list = [None] * (W * H)
                for cell, i in cyc.items():
                    order_list[i] = cell
            self._cache[key] = (cyc, order_list)
        return self._cache[key]

    def _build_cycle(self, W: int, H: int) -> Optional[Dict[Cell, int]]:
        if W % 2 == 0:
            return self._gen(W, H, transpose=False)
        if H % 2 == 0:
            return self._gen(H, W, transpose=True)
        return None  # both odd -> no Hamiltonian cycle

    def _gen(self, w: int, h: int, transpose: bool) -> Dict[Cell, int]:
        """Build a cycle where the first axis (length `w`, even) has a
        vertical return-corridor at index 0, and the rest zig-zags."""
        order: Dict[Cell, int] = {}
        idx = 0

        def put(a: int, b: int):
            nonlocal idx
            cell = (b, a) if transpose else (a, b)
            order[cell] = idx
            idx += 1

        put(0, 0)
        for b in range(1, h):          # down the corridor column
            put(0, b)
        for a in range(1, w):          # zig-zag the remaining columns
            if a % 2 == 1:
                for b in range(h - 1, 0, -1):
                    put(a, b)
            else:
                for b in range(1, h):
                    put(a, b)
        put(w - 1, 0)                  # step up, then return along row 0
        for a in range(w - 2, 0, -1):
            put(a, 0)
        return order

    # ------------------------------------------------------------------ #
    # Hamiltonian move selection with safe shortcuts
    # ------------------------------------------------------------------ #
    def _hamilton_move(self, W, H, body, apple, cyc, order_list) -> str:
        N = W * H
        head, tail = body[0], body[-1]
        body_set = set(body)
        head_idx = cyc[head]
        snake_len = len(body)

        def advance(cell: Cell) -> int:
            return (cyc[cell] - head_idx) % N

        chosen: Optional[Cell] = None

        # Take an apple-ward shortcut only while there's plenty of room.
        if apple is not None and snake_len < 0.5 * N:
            apple_adv = advance(apple)
            max_shortcut = advance(tail) - 1  # never overtake the tail
            best_adv = 0
            for dx, dy in NEIGH:
                n = (head[0] + dx, head[1] + dy)
                if not (0 <= n[0] < W and 0 <= n[1] < H):
                    continue
                if n in body_set and n != tail:
                    continue
                adv = advance(n)
                if 0 < adv <= max_shortcut and adv <= apple_adv and adv > best_adv:
                    best_adv, chosen = adv, n

        # Default: just follow the cycle to its successor cell.
        if chosen is None:
            chosen = order_list[(head_idx + 1) % N]

        # Safety net: never return a move that crashes.
        if not (0 <= chosen[0] < W and 0 <= chosen[1] < H) or (
            chosen in body_set and chosen != tail
        ):
            chosen = self._safest_neighbor(W, H, body)

        return self._dir(head, chosen)

    # ------------------------------------------------------------------ #
    # Fallback AI for odd x odd boards
    # ------------------------------------------------------------------ #
    def _fallback_move(self, W, H, body, apple, cur_dir) -> str:
        head, tail = body[0], body[-1]
        body_set = set(body)

        if apple is not None:
            path = self._bfs(head, apple, body_set - {tail}, W, H)
            if path:
                # Simulate eating the apple, then verify we can still
                # reach our tail (i.e. we won't seal ourselves in).
                new_body = (list(reversed(path)) + body)[: len(body) + 1]
                nb_set = set(new_body)
                if len(new_body) == W * H or self._bfs(
                    new_body[0], new_body[-1], nb_set - {new_body[-1]}, W, H
                ):
                    return self._dir(head, path[0])

        # No safe apple route: survive by maximizing reachable space.
        return self._dir(head, self._safest_neighbor(W, H, body))

    # ------------------------------------------------------------------ #
    # Utilities
    # ------------------------------------------------------------------ #
    def _safest_neighbor(self, W, H, body) -> Cell:
        head, tail = body[0], body[-1]
        blocked = set(body) - {tail}
        best, best_score = None, -1
        for dx, dy in NEIGH:
            n = (head[0] + dx, head[1] + dy)
            if not (0 <= n[0] < W and 0 <= n[1] < H) or n in blocked:
                continue
            score = self._flood(n, blocked, W, H)
            if score > best_score:
                best_score, best = score, n
        return best if best is not None else (head[0], head[1] - 1)

    def _flood(self, start, blocked, W, H) -> int:
        if not (0 <= start[0] < W and 0 <= start[1] < H) or start in blocked:
            return 0
        seen, dq, count = {start}, deque([start]), 0
        while dq:
            x, y = dq.popleft()
            count += 1
            for dx, dy in NEIGH:
                n = (x + dx, y + dy)
                if 0 <= n[0] < W and 0 <= n[1] < H and n not in seen and n not in blocked:
                    seen.add(n)
                    dq.append(n)
        return count

    def _bfs(self, start, goal, blocked, W, H) -> Optional[List[Cell]]:
        if start == goal:
            return [goal]
        prev = {start: None}
        dq = deque([start])
        while dq:
            cur = dq.popleft()
            for dx, dy in NEIGH:
                n = (cur[0] + dx, cur[1] + dy)
                if not (0 <= n[0] < W and 0 <= n[1] < H):
                    continue
                if n in prev or (n in blocked and n != goal):
                    continue
                prev[n] = cur
                if n == goal:
                    path, c = [], n
                    while c != start:
                        path.append(c)
                        c = prev[c]
                    return list(reversed(path))
                dq.append(n)
        return None

    def _dir(self, a: Cell, b: Cell) -> str:
        delta = (b[0] - a[0], b[1] - a[1])
        for name, mv in DIRECTIONS.items():
            if mv == delta:
                return name
        return "UP"  # only if fully trapped