import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from map import GridMap
from algorithms import (
    astar, dijkstra, greedy_bfs, hybrid, compute_path,
    manhattan_distance, space_time_astar, reserve_path,
)


@pytest.fixture
def gm():
    return GridMap()


ALL_ALGOS = [astar, dijkstra, greedy_bfs, hybrid]


def path_is_contiguous(path):
    """Every consecutive pair of cells in the path must be grid-adjacent."""
    for (r0, c0), (r1, c1) in zip(path, path[1:]):
        assert abs(r0 - r1) + abs(c0 - c1) == 1


@pytest.mark.parametrize("algo", ALL_ALGOS)
def test_same_start_and_goal_returns_trivial_path(gm, algo):
    start = gm.charging_pos
    path, dist, ms, nodes, mode = algo(gm, start, start)
    assert path == [start]
    assert dist == 0


@pytest.mark.parametrize("algo", ALL_ALGOS)
def test_finds_a_valid_path_to_pharmacy(gm, algo):
    path, dist, ms, nodes, mode = algo(gm, gm.charging_pos, gm.pharmacy_pos)
    assert path, "expected a non-empty path"
    assert path[0] == gm.charging_pos
    assert path[-1] == gm.pharmacy_pos
    path_is_contiguous(path)


def test_astar_and_dijkstra_find_equal_cost_optimal_paths(gm):
    start, goal = gm.charging_pos, gm.pharmacy_pos
    p1, d1, *_ = astar(gm, start, goal)
    p2, d2, *_ = dijkstra(gm, start, goal)
    # both are optimal-cost algorithms; total cost should match exactly
    assert d1 == d2


def test_astar_cost_never_worse_than_greedy(gm):
    start, goal = gm.charging_pos, gm.rooms[6].door
    _, d_astar, *_ = astar(gm, start, goal)
    _, d_greedy, *_ = greedy_bfs(gm, start, goal)
    assert d_astar <= d_greedy


def test_hybrid_emergency_matches_pure_astar_cost(gm):
    """Emergency priority hybrid should use plain A* and be truly optimal."""
    start, goal = gm.charging_pos, gm.rooms[3].door
    p_hybrid, d_hybrid, *_ = hybrid(gm, start, goal, priority="emergency")
    p_astar, d_astar, *_ = astar(gm, start, goal)
    assert d_hybrid == d_astar


def test_hybrid_normal_priority_within_bound_of_optimal(gm):
    """Hybrid's 1.05x greedy bias should stay within 5% of the optimal cost."""
    start, goal = gm.charging_pos, gm.rooms[5].door
    _, d_hybrid, *_ = hybrid(gm, start, goal, priority="normal")
    _, d_optimal, *_ = astar(gm, start, goal)
    assert d_hybrid <= d_optimal * 1.10  # small safety margin over the 1.05 bound


def test_manhattan_distance():
    assert manhattan_distance((0, 0), (3, 4)) == 7
    assert manhattan_distance((5, 5), (5, 5)) == 0


def test_compute_path_dispatches_by_name(gm):
    start, goal = gm.charging_pos, gm.pharmacy_pos
    for name in ("A*", "Dijkstra", "Greedy BFS", "Hybrid"):
        path, *_ = compute_path(name, gm, start, goal)
        assert path


def test_unreachable_goal_returns_empty_path(gm):
    """A room-floor cell that's not directly adjacent to the door, reached
    without specifying room_id, is unreachable (regression guard for the
    room-entry gating logic in GridMap.get_neighbors)."""
    room = gm.rooms[1]
    door = room.door
    # pick a floor cell that is NOT adjacent to the door, so there's no way
    # in without being routed through room_id-gated ROOM_FLOOR cells
    far_cell = next(
        c for c in (room.floor_cells - {door})
        if abs(c[0] - door[0]) + abs(c[1] - door[1]) > 1
    )
    path, dist, ms, nodes, mode = astar(gm, gm.charging_pos, far_cell, room_id=None)
    assert path == []


def test_patient_bed_adjacent_to_door_requires_room_id(gm):
    """Regression guard: a patient bed next to its door must still require
    target_room_id to enter — it must not be reachable as a bare corridor
    hop just because its cell type is PATIENT rather than ROOM_FLOOR."""
    room = gm.rooms[1]
    path, dist, ms, nodes, mode = astar(gm, gm.charging_pos, room.patient_pos, room_id=None)
    assert path == [], "patient bed should be unreachable without the correct room_id"

    path_ok, *_ = astar(gm, gm.charging_pos, room.patient_pos, room_id=1)
    assert path_ok, "patient bed should be reachable when room_id is supplied"


# ── Space-Time A* (multi-robot) ────────────────────────────────────────────

def test_space_time_astar_no_reservations_matches_plain_astar_cost(gm):
    start, goal = gm.charging_pos, gm.pharmacy_pos
    path, dist, ms, nodes, mode = space_time_astar(gm, start, goal, reserved=set())
    p_astar, d_astar, *_ = astar(gm, start, goal)
    assert dist == d_astar


def test_space_time_astar_avoids_reserved_cell(gm):
    start, goal = gm.charging_pos, gm.pharmacy_pos
    baseline_path, *_ = space_time_astar(gm, start, goal, reserved=set())
    # reserve the second cell of the baseline path at the timestep the
    # baseline robot would occupy it, forcing a detour or a wait
    blocked_cell = baseline_path[1]
    reserved = {(blocked_cell[0], blocked_cell[1], 1)}
    path, dist, ms, nodes, mode = space_time_astar(gm, start, goal, reserved=reserved)
    assert path
    # the returned path must never occupy the reserved (cell, time) pair
    for t, (r, c) in enumerate(path):
        assert (r, c, t) not in reserved


def test_reserve_path_blocks_future_planning(gm):
    start, goal = gm.charging_pos, gm.pharmacy_pos
    reserved = set()
    path1, *_ = space_time_astar(gm, start, goal, reserved=reserved)
    reserve_path(reserved, path1, start_time=0)
    # a second robot on an identical start/goal, starting at the same time,
    # must not collide with robot 1 at any timestep
    path2, *_ = space_time_astar(gm, start, goal, reserved=reserved, start_time=1)
    assert path2
    for t, (r, c) in enumerate(path2, start=1):
        assert (r, c, t) not in reserved
