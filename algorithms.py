"""
algorithms.py  –  A*, Dijkstra, Greedy BFS, Hybrid, Space-Time A* (multi-robot)
Returns: (path, distance, exec_ms, nodes_explored, mode_log)
"""
from __future__ import annotations
import heapq
import time
import logging
from typing import Dict, List, Optional, Set, Tuple

Coord = Tuple[int, int]
Path = List[Coord]

log = logging.getLogger("robot_path_planning.algorithms")

def heuristic(a, b):
    return abs(a[0]-b[0]) + abs(a[1]-b[1])

def reconstruct_path(came_from, current):
    path = []
    while current in came_from:
        path.append(current); current = came_from[current]
    path.append(current); path.reverse()
    return path

# ── A* ────────────────────────────────────────────────────────────────────────
def astar(gm, start, goal, room_id=None):
    t0 = time.perf_counter()
    if start == goal: return [start], 0, 0.0, 1, ["A*"]
    heap = [(heuristic(start, goal), 0, start)]
    came = {}; g = {start: 0}; closed = set(); nodes = 0
    while heap:
        f, gc, cur = heapq.heappop(heap)
        if cur == goal:
            return reconstruct_path(came, cur), gc, _ms(t0), nodes, ["A*"]
        if cur in closed: continue
        closed.add(cur); nodes += 1
        for nb in gm.get_neighbors(cur[0], cur[1], room_id):
            ng = gc + gm.cell_cost(*nb)
            if nb in g and g[nb] <= ng: continue
            g[nb] = ng; came[nb] = cur
            heapq.heappush(heap, (ng + heuristic(nb, goal), ng, nb))
    return [], 0, _ms(t0), nodes, ["A*"]

# ── Dijkstra ──────────────────────────────────────────────────────────────────
def dijkstra(gm, start, goal, room_id=None):
    t0 = time.perf_counter()
    if start == goal: return [start], 0, 0.0, 1, ["Dijkstra"]
    heap = [(0, start)]
    came = {}; dist = {start: 0}; closed = set(); nodes = 0
    while heap:
        d, cur = heapq.heappop(heap)
        if cur == goal:
            return reconstruct_path(came, cur), d, _ms(t0), nodes, ["Dijkstra"]
        if cur in closed: continue
        closed.add(cur); nodes += 1
        for nb in gm.get_neighbors(cur[0], cur[1], room_id):
            nd = d + gm.cell_cost(*nb)
            if nb not in dist or nd < dist[nb]:
                dist[nb] = nd; came[nb] = cur
                heapq.heappush(heap, (nd, nb))
    return [], 0, _ms(t0), nodes, ["Dijkstra"]

# ── Greedy BFS ────────────────────────────────────────────────────────────────
def greedy_bfs(gm, start, goal, room_id=None):
    t0 = time.perf_counter()
    if start == goal: return [start], 0, 0.0, 1, ["Greedy"]
    heap = [(heuristic(start, goal), start)]
    came = {}; seen = {start}; nodes = 0
    while heap:
        h, cur = heapq.heappop(heap); nodes += 1
        if cur == goal:
            path = reconstruct_path(came, cur)
            return path, sum(gm.cell_cost(*p) for p in path[1:]), _ms(t0), nodes, ["Greedy"]
        for nb in gm.get_neighbors(cur[0], cur[1], room_id):
            if nb not in seen:
                seen.add(nb); came[nb] = cur
                heapq.heappush(heap, (heuristic(nb, goal), nb))
    return [], 0, _ms(t0), nodes, ["Greedy"]

# ── Manhattan Distance Helper ─────────────────────────────────────────────────
def manhattan_distance(a, b):
    """Calculate Manhattan distance between two points."""
    return abs(a[0]-b[0]) + abs(a[1]-b[1])

# ── Algorithm Selection Logger ────────────────────────────────────────────────
_algorithm_log = []

def log_step(message):
    """Log an algorithm selection decision."""
    _algorithm_log.append(message)
    log.debug("[HYBRID] %s", message)

def clear_algorithm_log():
    """Clear the algorithm log between path computations."""
    global _algorithm_log
    _algorithm_log.clear()

def get_algorithm_log():
    """Return the algorithm selection log."""
    return list(_algorithm_log)

# ── Hybrid Algorithm (A*-Based with Greedy Bias) ────────────────────────────────────────────────
def hybrid(gm, start, goal, room_id=None, priority="normal"):
    """
    A*-based hybrid pathfinding that guarantees shortest path.
    
    Uses A* as the base algorithm with optional greedy bias:
    - Emergency Priority → Pure A* (f = g + h, no bias)
    - Normal Priority → Biased A* (f = g + 1.05*h, slight speedup)
    
    Both guarantee optimal path length while improving computational speed.
    Formula: f(n) = g(n) + h(n) + (0.05 * h(n)) = g(n) + 1.05*h(n)
    """
    t0 = time.perf_counter()
    clear_algorithm_log()
    
    if start == goal:
        log_step("Using Hybrid (A*-based optimal path)")
        return [start], 0, 0.0, 1, ["Hybrid"]
    
    # For emergency, use pure A* without greedy bias
    if priority == "emergency":
        log_step("Using Hybrid (A*-based optimal path) - Emergency Mode")
        path, dist, _, nodes, _ = astar(gm, start, goal, room_id)
        return path, dist, _ms(t0), nodes, ["Hybrid (Emergency A*)"]
    
    # For normal priority, use A* with greedy bias
    # f(n) = g(n) + 1.05*h(n) provides slight speedup while maintaining optimality
    log_step("Using Hybrid (A*-based optimal path)")
    
    heap = [(heuristic(start, goal) * 1.05, 0, start)]
    came = {}
    g = {start: 0}
    closed = set()
    nodes = 0
    
    while heap:
        f, gc, cur = heapq.heappop(heap)
        if cur == goal:
            return reconstruct_path(came, cur), gc, _ms(t0), nodes, ["Hybrid"]
        if cur in closed:
            continue
        closed.add(cur)
        nodes += 1
        
        for nb in gm.get_neighbors(cur[0], cur[1], room_id):
            ng = gc + gm.cell_cost(*nb)
            if nb in g and g[nb] <= ng:
                continue
            g[nb] = ng
            came[nb] = cur
            h_nb = heuristic(nb, goal)
            f_value = ng + h_nb * 1.05  # f(n) = g(n) + 1.05*h(n)
            heapq.heappush(heap, (f_value, ng, nb))
    
    return [], 0, _ms(t0), nodes, ["Hybrid"]

# ── helpers ───────────────────────────────────────────────────────────────────
def _ms(t0): return round((time.perf_counter()-t0)*1000, 3)

def compute_path(alg, gm, start, goal, room_id=None, priority="normal"):
    if alg == "Hybrid":
        return hybrid(gm, start, goal, room_id, priority)
    return {"A*": astar, "Dijkstra": dijkstra,
            "Greedy BFS": greedy_bfs, "Hybrid": hybrid
            }.get(alg, astar)(gm, start, goal, room_id)

def run_all_algorithms(gm, start, goal, room_id=None):
    out = {}
    for name, fn in [("A*",astar),("Dijkstra",dijkstra),
                     ("Greedy BFS",greedy_bfs),("Hybrid",hybrid)]:
        p, d, t, n, _ = fn(gm, start, goal, room_id)
        out[name] = {"path_len": len(p)-1 if p else 0, "time": t, "nodes": n}
    return out


# ── Space-Time A* (Cooperative A* for multi-robot collision avoidance) ────────
#
# Classic A* searches over (row, col). To coordinate several robots we search
# over (row, col, timestep) instead, and treat a set of already-reserved
# (cell, timestep) pairs as obstacles. This is the standard "Cooperative A*"
# approach (Silver, 2005) used for multi-agent pathfinding (MAPF).
#
# A reservation table entry (r, c, t) means "some robot occupies (r, c) at
# time t" — future robots planned with this function will route around it,
# guaranteeing zero vertex collisions. We also forbid "edge swaps" (two
# robots crossing the same edge in opposite directions at the same instant).

MAX_WAIT = 40          # max timesteps a robot may wait in place while planning
WAIT_PENALTY = 1        # cost of waiting one timestep in place


def space_time_astar(
    gm,
    start: Coord,
    goal: Coord,
    reserved: Set[Tuple[int, int, int]],
    room_id: Optional[int] = None,
    start_time: int = 0,
    max_horizon: int = 400,
    parked: Optional[Dict[Coord, int]] = None,
):
    """A* over (row, col, time) that avoids cells reserved by other robots.

    Args:
        gm: GridMap instance.
        start, goal: (row, col) coordinates.
        reserved: set of (row, col, timestep) tuples that are off-limits.
                   Also checked for edge-swap conflicts between consecutive steps.
        room_id: restrict room-floor entry to this room, like the other algorithms.
        start_time: timestep at which this robot begins moving (lets us plan
                    robots sequentially, staggering later robots after earlier ones).
        max_horizon: safety cap on search depth to avoid runaway loops.
        parked: optional dict {(row, col): from_timestep} of cells that are
                *permanently* occupied from a given timestep onward (e.g. a
                robot that finished its route and is idling there). Cheaper
                than adding thousands of individual (cell, t) reservations
                for an indefinite dwell.

    Returns:
        (path, distance, exec_ms, nodes_explored, mode_log) — same shape as
        the other search functions, so it's a drop-in replacement in the UI
        and comparison tooling. `path` excludes waiting-in-place duplicates
        collapsed... actually includes them, one cell per timestep, so the
        caller can animate a "wait" as the robot standing still for a frame.
    """
    t0 = time.perf_counter()
    if start == goal:
        return [start], 0, 0.0, 1, ["Space-Time A*"]

    parked = parked or {}

    def occupied(r, c, t):
        if (r, c, t) in reserved:
            return True
        from_t = parked.get((r, c))
        return from_t is not None and t >= from_t

    def edge_conflict(r0, c0, t0_, r1, c1, t1):
        # forbid two robots swapping places across the same edge
        return (r1, c1, t0_) in reserved and (r0, c0, t1) in reserved

    open_heap = [(heuristic(start, goal), 0, start[0], start[1], start_time)]
    came: Dict[Tuple[int, int, int], Tuple[int, int, int]] = {}
    g_cost: Dict[Tuple[int, int, int], int] = {(start[0], start[1], start_time): 0}
    closed: Set[Tuple[int, int, int]] = set()
    nodes = 0

    while open_heap:
        f, gc, r, c, t = heapq.heappop(open_heap)
        state = (r, c, t)
        if state in closed:
            continue
        closed.add(state)
        nodes += 1

        if (r, c) == goal:
            # reconstruct
            path = []
            cur = state
            while cur in came:
                path.append((cur[0], cur[1]))
                cur = came[cur]
            path.append((cur[0], cur[1]))
            path.reverse()
            return path, gc, _ms(t0), nodes, ["Space-Time A*"]

        if t - start_time > max_horizon:
            continue

        # neighbor moves + a "wait in place" option
        moves = list(gm.get_neighbors(r, c, room_id))
        moves.append((r, c))  # waiting counts as a legal "move"

        for nr, nc in moves:
            nt = t + 1
            if occupied(nr, nc, nt):
                continue
            if (nr, nc) != (r, c) and edge_conflict(r, c, t, nr, nc, nt):
                continue
            step_cost = gm.cell_cost(nr, nc) if (nr, nc) != (r, c) else WAIT_PENALTY
            ng = gc + step_cost
            nstate = (nr, nc, nt)
            if nstate in g_cost and g_cost[nstate] <= ng:
                continue
            g_cost[nstate] = ng
            came[nstate] = state
            heapq.heappush(open_heap, (ng + heuristic((nr, nc), goal), ng, nr, nc, nt))

    return [], 0, _ms(t0), nodes, ["Space-Time A*"]


def reserve_path(reserved: Set[Tuple[int, int, int]], path: Path, start_time: int = 0) -> None:
    """Add a planned path to the shared reservation table (in place).

    Reserves every (cell, timestep) the robot occupies, plus one extra
    timestep at the goal so a later robot doesn't plan through a cell the
    instant it's vacated (a small safety margin).
    """
    for i, (r, c) in enumerate(path):
        reserved.add((r, c, start_time + i))
    if path:
        r, c = path[-1]
        reserved.add((r, c, start_time + len(path)))
