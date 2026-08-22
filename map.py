"""
map.py  –  20×20 grid, 6 rooms, special entities, predefined corridor obstacles

The hospital layout is data-driven: the default floor plan lives in
config/hospital_layout.json and is loaded by GridMap.from_config(). This
means a new floor plan (more rooms, a different building shape, different
fixed obstacles) can be authored without touching any Python code.
GridMap() with no arguments still builds the original hardcoded layout for
backwards compatibility with existing scripts.
"""
import json
import os

GRID_W = 20
GRID_H = 20

EMPTY      = 0
WALL       = 1
DOOR       = 2
ROOM_FLOOR = 3
CHARGING   = 4
PHARMACY   = 5
PATIENT    = 6
RECEPTION  = 7
BILLING    = 8

# ── cells that must never receive a dynamic obstacle ──────────────────────────
_PROTECTED = {WALL, DOOR, ROOM_FLOOR, CHARGING, PHARMACY, PATIENT, RECEPTION, BILLING}


class Room:
    def __init__(self, room_id, cells, door, patient_pos, label):
        self.room_id     = room_id
        self.cells       = set(cells)
        self.floor_cells = set()
        self.door        = door
        self.patient_pos = patient_pos
        self.label       = label
        self.priority    = "normal"
        self.delivered   = False


DEFAULT_CONFIG_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "config", "hospital_layout.json"
)


class GridMap:
    def __init__(self, config=None):
        """Build a hospital grid.

        Args:
            config: optional dict (already-parsed layout config). If None,
                    the original hardcoded layout is used unchanged, so
                    existing code (`GridMap()`) keeps working exactly as
                    before. Use GridMap.from_config(path) to load a JSON
                    layout file instead.
        """
        global GRID_W, GRID_H
        self.config = config
        if config is not None:
            GRID_W = config.get("grid_width", GRID_W)
            GRID_H = config.get("grid_height", GRID_H)

        self.grid               = [[EMPTY] * GRID_W for _ in range(GRID_H)]
        self.rooms              = {}
        self.obstacles          = set()   # dynamic
        self.fixed_obstacles    = set()   # pre-placed, shown differently
        self._room_cell_cache   = {}      # (r,c) -> room_id
        self._build_environment()

    @classmethod
    def from_config(cls, path=DEFAULT_CONFIG_PATH):
        """Build a GridMap from a JSON layout file. See config/hospital_layout.json."""
        with open(path, "r") as f:
            config = json.load(f)
        return cls(config=config)

    # ── construction ─────────────────────────────────────────────────────────

    def _build_environment(self):
        self._place_rooms()
        self._place_special_cells()
        self._place_fixed_obstacles()
        self._build_cache()

    def _place_rooms(self):
        if self.config is not None:
            for room in self.config["rooms"]:
                self._make_room(
                    room["id"], room["r0"], room["r1"], room["c0"], room["c1"],
                    door=tuple(room["door"]), patient=tuple(room["patient"]),
                    label=room["label"],
                )
            return
        # 3 left-side rooms (cols 1-3, reduced size)
        self._make_room(1, 1, 5,   1, 3, door=(3, 3),  patient=(3, 2),  label="Room 1")
        self._make_room(2, 7, 11,  1, 3, door=(9, 3),  patient=(9, 2),  label="Room 2")
        self._make_room(3,13, 17,  1, 3, door=(15, 3), patient=(15, 2), label="Room 3")
        # 3 bottom rooms (reduced size)
        self._make_room(4,15, 18,  5,  8, door=(15, 6),  patient=(17, 6),  label="Room 4")
        self._make_room(5,15, 18, 10, 13, door=(15, 11), patient=(17, 11), label="Room 5")
        self._make_room(6,15, 18, 15, 18, door=(15, 16), patient=(17, 16), label="Room 6")

    def _make_room(self, room_id, r0, r1, c0, c1, door, patient, label):
        cells, floor_cells = [], []
        for r in range(r0, r1 + 1):
            for c in range(c0, c1 + 1):
                cells.append((r, c))
                border = r in (r0, r1) or c in (c0, c1)
                if border:
                    if (r, c) == door:
                        self.grid[r][c] = DOOR
                        floor_cells.append((r, c))
                    else:
                        self.grid[r][c] = WALL
                else:
                    self.grid[r][c] = ROOM_FLOOR
                    floor_cells.append((r, c))
        self.grid[patient[0]][patient[1]] = PATIENT
        room = Room(room_id, cells, door, patient, label)
        room.floor_cells = set(floor_cells)
        self.rooms[room_id] = room

    def _place_special_cells(self):
        if self.config is not None:
            sc = self.config["special_cells"]
            self.charging_pos  = tuple(sc["charging"])
            self.pharmacy_pos  = tuple(sc["pharmacy"])
            self.reception_pos = tuple(sc["reception"])
            self.billing_pos   = tuple(sc["billing"])
        else:
            self.charging_pos  = (1, 18)
            self.pharmacy_pos  = (2, 10)
            self.reception_pos = (0,  6)
            self.billing_pos   = (7, 18)
        self.grid[self.charging_pos[0]][self.charging_pos[1]]   = CHARGING
        self.grid[self.pharmacy_pos[0]][self.pharmacy_pos[1]]   = PHARMACY
        self.grid[self.reception_pos[0]][self.reception_pos[1]] = RECEPTION
        self.grid[self.billing_pos[0]][self.billing_pos[1]]     = BILLING

    def _place_fixed_obstacles(self):
        """Pre-placed corridor obstacles – never block all paths."""
        if self.config is not None:
            candidates = [tuple(p) for p in self.config.get("fixed_obstacles", [])]
        else:
            candidates = [
                (5, 8), (5, 14), (10, 7), (10, 12), (10, 17),
                (3, 9), (7, 9),  (3, 15),
            ]
        for r, c in candidates:
            if self.grid[r][c] == EMPTY:
                self.fixed_obstacles.add((r, c))

    def _build_cache(self):
        self._room_cell_cache.clear()
        for room in self.rooms.values():
            for pos in room.cells:
                self._room_cell_cache[pos] = room.room_id

    # ── pathfinding API ───────────────────────────────────────────────────────

    def get_neighbors(self, r, c, target_room_id=None):
        blocked = self.obstacles | self.fixed_obstacles
        out = []
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            nr, nc = r+dr, c+dc
            if not (0 <= nr < GRID_H and 0 <= nc < GRID_W): continue
            if (nr, nc) in blocked: continue
            cell = self.grid[nr][nc]
            if cell == WALL: continue
            if cell in (ROOM_FLOOR, PATIENT):
                # Gate ANY interior room cell (floor or patient bed) by
                # target_room_id, not just plain floor cells. Patient beds
                # are their own cell type, so without this check a bed that
                # happens to sit next to its door (like Room 1) could be
                # entered by a robot that was never routed into that room.
                if target_room_id is None:
                    continue
                if self._room_cell_cache.get((nr,nc)) != target_room_id:
                    continue
            out.append((nr, nc))
        return out

    def cell_cost(self, r, c):
        """Calculate cell traversal cost with safety penalty for obstacle-adjacent cells.
        
        Base cost: 1
        Safety penalty: +2 if adjacent to obstacle (reduces collision risk)
        Special cells: DOOR (+1), RECEPTION/BILLING (+2)
        """
        base_cost = 1
        
        # Check if cell is adjacent to an obstacle (dynamic or fixed)
        blocked = self.obstacles | self.fixed_obstacles
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < GRID_H and 0 <= nc < GRID_W:
                if (nr, nc) in blocked:
                    base_cost += 2  # Safety penalty
                    break
        
        # Add special cell costs on top of base cost
        cell = self.grid[r][c]
        if cell == DOOR:
            return base_cost + 1  # Door: 2 or 3
        if cell in (RECEPTION, BILLING):
            return base_cost + 2  # Reception/Billing: 3 or 5
        if (r, c) in self.fixed_obstacles:
            return 99  # Hard block for fixed obstacles
        
        return base_cost

    def get_room_of_cell(self, r, c):
        return self._room_cell_cache.get((r, c))

    def is_room_cell(self, r, c):
        room_id = self._room_cell_cache.get((r, c))
        if room_id is None: return None
        room = self.rooms[room_id]
        if (r, c) in room.floor_cells and (r, c) != room.door:
            return room_id
        return None

    # ── obstacle management ───────────────────────────────────────────────────

    def add_obstacle(self, r, c):
        """Only EMPTY corridor cells – never rooms, doors or special cells, and not adjacent to doors."""
        if self.grid[r][c] in _PROTECTED:         return False
        if (r, c) in self.fixed_obstacles:         return False
        if (r, c) in self.obstacles:               return False
        # extra guard: must be a true corridor cell
        room_id = self._room_cell_cache.get((r, c))
        if room_id is not None:                    return False
        # ── guard: don't place adjacent to any door ────────────────────
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            nr, nc = r+dr, c+dc
            if 0 <= nr < GRID_H and 0 <= nc < GRID_W:
                if self.grid[nr][nc] == DOOR:
                    return False  # Don't place obstacle adjacent to door
        self.obstacles.add((r, c))
        return True

    def remove_obstacle(self, r, c):
        self.obstacles.discard((r, c))

    def is_corridor(self, r, c):
        """True iff the cell is an open corridor (not room, not wall, not special)."""
        if not (0 <= r < GRID_H and 0 <= c < GRID_W): return False
        if self.grid[r][c] != EMPTY:               return False
        if (r, c) in self._room_cell_cache:        return False
        if (r, c) in self.fixed_obstacles:         return False
        return True

    def is_walkable(self, r, c):
        if not (0 <= r < GRID_H and 0 <= c < GRID_W): return False
        if (r, c) in self.obstacles:               return False
        if (r, c) in self.fixed_obstacles:         return False
        return self.grid[r][c] != WALL

