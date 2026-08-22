import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from map import GridMap, WALL, DOOR, ROOM_FLOOR


@pytest.fixture
def gm():
    return GridMap()


def test_six_rooms_created(gm):
    assert len(gm.rooms) == 6


def test_special_cells_placed(gm):
    assert gm.charging_pos is not None
    assert gm.pharmacy_pos is not None
    assert gm.reception_pos is not None
    assert gm.billing_pos is not None
    # all special cells must be distinct
    specials = {gm.charging_pos, gm.pharmacy_pos, gm.reception_pos, gm.billing_pos}
    assert len(specials) == 4


def test_every_room_has_exactly_one_door(gm):
    for room in gm.rooms.values():
        doors_in_room = [c for c in room.cells if gm.grid[c[0]][c[1]] == DOOR]
        assert len(doors_in_room) == 1
        assert doors_in_room[0] == room.door


def test_room_floor_is_walkable_only_with_room_id(gm):
    room = gm.rooms[1]
    floor_cell = next(iter(room.floor_cells - {room.door}))
    # without specifying the room, floor cells are not returned as neighbors
    r, c = floor_cell
    neighbors_no_room = gm.get_neighbors(r, c, target_room_id=None)
    for nb in neighbors_no_room:
        assert gm.grid[nb[0]][nb[1]] != ROOM_FLOOR or nb == room.door


def test_add_obstacle_rejects_protected_cells(gm):
    # can't place an obstacle on a door, wall, or room floor
    door = gm.rooms[1].door
    assert gm.add_obstacle(*door) is False
    room_floor = next(iter(gm.rooms[1].floor_cells - {door}))
    assert gm.add_obstacle(*room_floor) is False


def test_add_obstacle_rejects_adjacent_to_door(gm):
    door = gm.rooms[1].door
    dr, dc = door
    for delta in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nr, nc = dr + delta[0], dc + delta[1]
        if gm.is_corridor(nr, nc):
            assert gm.add_obstacle(nr, nc) is False


def test_add_obstacle_accepts_open_corridor(gm):
    # find any true corridor cell far from doors
    found = False
    for r in range(20):
        for c in range(20):
            if gm.is_corridor(r, c):
                ok = gm.add_obstacle(r, c)
                if ok:
                    found = True
                    assert (r, c) in gm.obstacles
                    gm.remove_obstacle(r, c)
                    assert (r, c) not in gm.obstacles
                    break
        if found:
            break
    assert found, "expected at least one placeable corridor cell"


def test_cell_cost_penalizes_fixed_obstacle_adjacency(gm):
    fo = next(iter(gm.fixed_obstacles))
    r, c = fo
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nr, nc = r + dr, c + dc
        if gm.is_walkable(nr, nc) and (nr, nc) not in gm.fixed_obstacles:
            assert gm.cell_cost(nr, nc) >= 3  # base(1) + safety penalty(2)
            break


def test_from_config_matches_default_layout():
    default = GridMap()
    from_cfg = GridMap.from_config()
    assert default.rooms.keys() == from_cfg.rooms.keys()
    assert default.charging_pos == from_cfg.charging_pos
    assert default.fixed_obstacles == from_cfg.fixed_obstacles
