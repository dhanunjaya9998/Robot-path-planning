"""
ui_pygame.py  –  Professional Hospital Robot Delivery Dashboard
Resolution: 1400 × 900  |  Cell: 35 px  |  Theme: dark navy + clinical white
Architecture: Game loop → RobotController (movement) → GridRenderer (draw only)
"""

import pygame, math, random, time
import logging

log = logging.getLogger("robot_path_planning.ui")

# ═══════════════════════════════════════════════════════════════════════════════
#  PALETTE
# ═══════════════════════════════════════════════════════════════════════════════
class P:
    BG           = ( 13,  18,  35)   # deep navy background
    PANEL        = ( 22,  30,  55)   # panel bg
    PANEL_BORDER = ( 45,  60, 100)   # panel border
    HDR          = ( 15,  22,  45)   # section header bg
    HDR_LINE     = ( 50,  90, 200)   # header left-accent bar

    # grid
    GRID_BG      = (248, 250, 255)   # near-white grid
    GRID_LINE    = (210, 218, 232)
    WALL         = ( 28,  32,  50)
    ROOM_FLOOR   = (225, 235, 252)
    DOOR         = ( 30, 190,  80)
    CHARGING     = ( 35, 200, 120)
    PHARMACY     = (215, 185,  25)
    PATIENT      = (210,  45,  45)
    PATIENT_EMG  = (255,  70,  20)
    RECEPTION    = ( 60, 175, 225)
    BILLING      = (230, 130,  30)
    OBSTACLE_DYN = (155,  30, 190)   # purple
    OBSTACLE_FIX = ( 80,  90, 115)   # grey

    ROBOT        = ( 35, 115, 250)
    ROBOT_RING   = (100, 170, 255)
    ROBOT_PAUSE  = (255, 180,  30)   # amber when paused

    PATH_ACTIVE  = ( 35, 115, 250)   # bright blue
    PATH_OLD     = (160, 190, 240)   # faded blue
    TRAIL        = (180, 210, 255)   # even fainter

    # text
    TXT          = (230, 235, 250)
    TXT_DIM      = (110, 130, 170)
    TXT_EMG      = (255,  80,  50)
    TXT_OK       = ( 50, 210, 120)
    TXT_WARN     = (255, 190,  40)
    TXT_ACCENT   = ( 80, 150, 255)
    WHITE        = (255, 255, 255)

    # buttons
    BTN_GREEN    = ( 38, 168,  78)
    BTN_GREEN_H  = ( 28, 138,  58)
    BTN_BLUE     = ( 38, 105, 220)
    BTN_BLUE_H   = ( 28,  80, 180)
    BTN_RED      = (200,  42,  42)
    BTN_RED_H    = (165,  28,  28)
    BTN_GREY     = ( 70,  88, 130)
    BTN_GREY_H   = ( 55,  70, 108)
    BTN_AMBER    = (195, 140,  20)
    BTN_AMBER_H  = (160, 110,  10)


# ═══════════════════════════════════════════════════════════════════════════════
#  LAYOUT CONSTANTS
# ═══════════════════════════════════════════════════════════════════════════════
WIN_W    = 1400
WIN_H    = 900
TOP_H    = 54        # title bar
BOT_H    = 52        # bottom bar
LEFT_W   = 285       # left panel
RIGHT_W  = 305       # right panel
PAD      = 10

CELL     = 35        # pixels per grid cell
GRID_PX  = CELL * 20   # = 700

GRID_OX  = LEFT_W + PAD          # grid left edge x
GRID_OY  = TOP_H  + PAD          # grid top  edge y


# ═══════════════════════════════════════════════════════════════════════════════
#  UTILITY
# ═══════════════════════════════════════════════════════════════════════════════
def rrect(surf, color, rect, r=6, width=0):
    pygame.draw.rect(surf, color, rect, width, border_radius=r)

def label(surf, font, text, pos, color=P.TXT, anchor="topleft"):
    img = font.render(text, True, color)
    setattr(img.get_rect(), anchor, pos)
    r = img.get_rect()
    setattr(r, anchor, pos)
    surf.blit(img, r)

def clip(font, text, max_w):
    while font.size(text)[0] > max_w and len(text) > 3:
        text = text[:-2] + "…"
    return text

def lerp(a, b, t): return a + (b - a) * t


# ═══════════════════════════════════════════════════════════════════════════════
#  BUTTON
# ═══════════════════════════════════════════════════════════════════════════════
class Button:
    def __init__(self, x, y, w, h, text, col, hov, tcol=P.WHITE, radius=7):
        self.r    = pygame.Rect(x, y, w, h)
        self.text = text
        self.col  = col; self.hov = hov; self.tcol = tcol
        self.rad  = radius
        self._h   = False
        self.font = None

    def set_font(self, f): self.font = f

    def draw(self, surf, disabled=False):
        c = P.PANEL_BORDER if disabled else (self.hov if self._h else self.col)
        rrect(surf, c, self.r, self.rad)
        if self.font:
            img = self.font.render(self.text, True,
                                   P.TXT_DIM if disabled else self.tcol)
            surf.blit(img, img.get_rect(center=self.r.center))

    def handle(self, ev):
        if ev.type == pygame.MOUSEMOTION:
            self._h = self.r.collidepoint(ev.pos)
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if self.r.collidepoint(ev.pos): return True
        return False


# ═══════════════════════════════════════════════════════════════════════════════
#  RADIO SELECTOR
# ═══════════════════════════════════════════════════════════════════════════════
class RadioGroup:
    LABELS = ["A*  (A Star)", "Dijkstra", "Greedy Best-First", "Hybrid  (G+A*+D)"]
    KEYS   = ["A*", "Dijkstra", "Greedy BFS", "Hybrid"]

    def __init__(self, x, y, fonts):
        self.x = x; self.y = y; self.fonts = fonts
        self.sel = 3
        self._rects = []

    def draw(self, surf):
        self._rects.clear()
        for i, lbl in enumerate(self.LABELS):
            ry  = self.y + i * 26
            cr  = pygame.Rect(self.x, ry + 3, 14, 14)
            self._rects.append(cr)
            pygame.draw.circle(surf, P.PANEL_BORDER, cr.center, 7, 2)
            if self.sel == i:
                pygame.draw.circle(surf, P.TXT_ACCENT, cr.center, 4)
            surf.blit(self.fonts["sm"].render(lbl, True, P.TXT),
                      (self.x + 22, ry + 1))

    def handle(self, ev):
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            for i, r in enumerate(self._rects):
                if r.inflate(30, 10).collidepoint(ev.pos):
                    self.sel = i; return True
        return False

    @property
    def value(self): return self.KEYS[self.sel]


# ═══════════════════════════════════════════════════════════════════════════════
#  ROBOT CONTROLLER  (pure logic – no drawing)
# ═══════════════════════════════════════════════════════════════════════════════
class RobotController:
    BASE_SPEED = 1.2        # px per frame at slider=0
    MAX_SPEED  = 4.0        # px per frame at slider=1
    PAUSE_FRAMES = 55       # ~0.9 sec pause on reroute (@ 60 fps)

    def __init__(self, gm, scheduler, start_grid):
        self.gm        = gm
        self.scheduler = scheduler

        self.grid_pos   = list(start_grid)   # [r, c]  current cell
        self.px         = [0.0, 0.0]         # pixel position (set by renderer)
        self.target_px  = [0.0, 0.0]

        self.path_queue  = []    # remaining cells to visit
        self.active_path = []    # full path for rendering
        self.old_path    = []    # faded overlay after reroute
        self.trail       = []    # visited cells

        self.pause_cnt   = 0     # countdown frames
        self.speed_frac  = 0.4   # 0..1 from slider

        self.started     = False
        self.running     = False

        self.status      = {}
        self.mode_label  = ""    # "Greedy → A*" etc.

        # Obstacle log entries: (str_pos, str_time)
        self.obs_log: list = []
        
        # Track all algorithms used during delivery
        self.algo_history: list = []  # list of (waypoint_label, algorithm_mode)

    # ── start / stop ──────────────────────────────────────────────────────────

    def start(self, start_px):
        self.px        = list(start_px)
        self.target_px = list(start_px)
        self.trail.clear()
        self.obs_log.clear()
        self.algo_history.clear()
        self.old_path.clear()
        self.active_path.clear()
        self.path_queue.clear()
        self.pause_cnt = 0
        self.started   = True
        self.running   = True
        self._request_next()

    def stop(self):
        self.running = False

    def reset(self, start_grid, start_px):
        self.grid_pos  = list(start_grid)
        self.px        = list(start_px)
        self.target_px = list(start_px)
        self.path_queue.clear()
        self.active_path.clear()
        self.old_path.clear()
        self.trail.clear()
        self.obs_log.clear()
        self.algo_history.clear()
        self.pause_cnt = 0
        self.started = False
        self.running = False
        self.status  = {}
        self.mode_label = ""

    # ── update (call every frame) ─────────────────────────────────────────────

    def update(self, cell_center_fn):
        if not self.running: return
        if self.pause_cnt > 0:
            self.pause_cnt -= 1; return

        speed = self.BASE_SPEED + self.speed_frac * (self.MAX_SPEED - self.BASE_SPEED)
        speed *= 0.6  # Slow down for better visualization

        dx = self.target_px[0] - self.px[0]
        dy = self.target_px[1] - self.px[1]
        d  = math.hypot(dx, dy)

        if d < speed:
            self.px = list(self.target_px)
            if self.path_queue:
                nxt = self.path_queue.pop(0)
                self.grid_pos = list(nxt)
                if nxt not in self.trail: self.trail.append(nxt)
                if len(self.trail) > 400: self.trail.pop(0)
                self.target_px = list(cell_center_fn(*nxt))
            else:
                self.scheduler.advance_waypoint()
                if self.scheduler.is_done():
                    self.running = False
                else:
                    self._request_next()
        else:
            self.px[0] += (dx / d) * speed
            self.px[1] += (dy / d) * speed

    # ── obstacle injection ────────────────────────────────────────────────────

    def add_smart_obstacle(self):
        """
        SAFE obstacle placement with path validation.
        - Appears ahead of robot on path
        - Only placed on corridor cells
        - Skips doors and adjacent cells
        - Validates no paths are blocked before confirming
        """
        gm = self.gm

        if not self.path_queue:
            return

        # Try positions ahead of robot
        for offset in range(1, 6):
            if offset >= len(self.path_queue):
                break

            r, c = self.path_queue[offset]

            # Skip if on door (grid value 2 = DOOR)
            if gm.grid[r][c] == 2:
                continue

            # Try to place obstacle using safe method
            if not gm.add_obstacle(r, c):
                continue

            # Check if path still exists
            current_pos = tuple(self.grid_pos)
            path, _, _ = self.scheduler.recompute_path(current_pos)

            if path and len(path) > 1:
                # Safe to keep – path exists
                ts = time.strftime("%M:%S")
                self.obs_log.append((f"({r},{c})", ts))
                if len(self.obs_log) > 8:
                    self.obs_log.pop(0)
                log.info("Obstacle placed at %s", (r, c))
                self._reroute()
                return
            else:
                # Revert (would block all paths)
                gm.obstacles.remove((r, c))

        log.warning("No safe obstacle placement found")

    # ── internal ─────────────────────────────────────────────────────────────

    def _request_next(self):
        if self.scheduler.is_done():
            self.running = False; return
        
        # Get next waypoint target
        target_wp = self.scheduler.get_next_waypoint()
        if target_wp is None:
            log.debug("No target waypoint assigned")
            self.running = False; return
        
        target_pos = target_wp["pos"]
        current_pos = tuple(self.grid_pos)
        
        # Compute path to next waypoint
        path, _, _ = self.scheduler.compute_next_path(current_pos)
        
        log.info("Path request: %s -> %s", current_pos, target_pos)
        log.info("Path length: %d, nodes explored: %d", len(path)-1 if path else 0, self.scheduler.nodes_explored)
        
        if path and len(path) > 1:
            self.old_path    = list(self.active_path)
            self.active_path = path
            self.path_queue  = path[1:]
            self.status      = self.scheduler.get_status()
            ml = self.status.get("mode_log", [])
            self.mode_label  = " → ".join(ml) if ml else self.scheduler.algorithm
            # Record algorithm used for this waypoint
            wp_label = self.status.get("target", "Unknown")
            algo_mode = self.mode_label or self.scheduler.algorithm
            self.algo_history.append((wp_label, algo_mode))
            log.debug("Moving via %s", self.mode_label)
        elif path and len(path) == 1:
            # Already at target
            log.debug("Already at target, advancing waypoint")
            self.scheduler.advance_waypoint()
            if not self.scheduler.is_done():
                self._request_next()
            else:
                self.running = False
        else:
            # Empty path - try to recalculate
            log.error("Empty path from %s to %s. Check grid connectivity.", current_pos, target_pos)
            log.debug("Grid obstacles: %s", self.gm.obstacles)
            log.debug("Fixed obstacles: %s", self.gm.fixed_obstacles)
            # Don't stop immediately - could be temporary blockage
            self.pause_cnt = 30  # Retry after pause
            self._request_next_retry_counter = getattr(self, '_request_next_retry_counter', 0) + 1
            if self._request_next_retry_counter > 3:
                log.error("Path calculation failed multiple times. Stopping.")
                self.running = False
                self._request_next_retry_counter = 0
            # Will retry on next frame if not stopped

    def _reroute(self):
        self.pause_cnt = self.PAUSE_FRAMES
        current_pos = tuple(self.grid_pos)
        path, _, _ = self.scheduler.recompute_path(current_pos)
        
        log.info("Recalculating route from %s", current_pos)
        log.info("New path length: %d", len(path)-1 if path else 0)
        
        if path and len(path) > 1:
            self.old_path    = list(self.active_path)
            self.active_path = path
            self.path_queue  = path[1:]
            self.status      = self.scheduler.get_status()
            ml = self.status.get("mode_log", [])
            self.mode_label  = " → ".join(ml) if ml else self.scheduler.algorithm
            # Update the history entry for reroute
            if self.algo_history:
                wp_label, _ = self.algo_history[-1]
                algo_mode = self.mode_label or self.scheduler.algorithm
                self.algo_history[-1] = (f"{wp_label} (reroute)", algo_mode)
            log.info("Reroute successful via %s", self.mode_label)
        else:
            log.error("No valid path available due to obstacle")
            self.running = False

    @property
    def is_paused(self): return self.pause_cnt > 0


# ═══════════════════════════════════════════════════════════════════════════════
#  GRID RENDERER  (draw-only, no logic)
# ═══════════════════════════════════════════════════════════════════════════════
class GridRenderer:
    from map import (EMPTY, WALL, DOOR, ROOM_FLOOR, CHARGING, PHARMACY,
                     PATIENT, RECEPTION, BILLING)

    CELL_COLORS = {
        EMPTY:      P.GRID_BG,
        WALL:       P.WALL,
        DOOR:       P.DOOR,
        ROOM_FLOOR: P.ROOM_FLOOR,
        CHARGING:   P.CHARGING,
        PHARMACY:   P.PHARMACY,
        PATIENT:    P.PATIENT,
        RECEPTION:  P.RECEPTION,
        BILLING:    P.BILLING,
    }

    def __init__(self, gm, ox, oy):
        self.gm = gm
        self.ox = ox; self.oy = oy

    def cell_rect(self, r, c):
        return pygame.Rect(self.ox + c*CELL, self.oy + r*CELL, CELL, CELL)

    def cell_center(self, r, c):
        rc = self.cell_rect(r, c)
        return float(rc.centerx), float(rc.centery)

    def draw(self, surf, robot: RobotController, blink: bool, fonts: dict):
        gm  = self.gm
        obs = gm.obstacles
        fix = gm.fixed_obstacles

        path_set  = set(robot.active_path)
        old_set   = set(robot.old_path) - path_set
        trail_set = set(robot.trail)

        # ── background ──────────────────────────────────────────────────────
        pygame.draw.rect(surf, P.GRID_BG,
                         pygame.Rect(self.ox, self.oy, GRID_PX, GRID_PX))

        # ── cells ────────────────────────────────────────────────────────────
        for r in range(20):
            for c in range(20):
                rect = self.cell_rect(r, c)
                cell = gm.grid[r][c]
                pos  = (r, c)

                # base colour
                col = self.CELL_COLORS.get(cell, P.GRID_BG)

                # patient blink
                if cell == self.PATIENT:
                    emg = any(rm.patient_pos == pos and rm.priority == "emergency"
                              for rm in gm.rooms.values())
                    col = (P.PATIENT_EMG if blink else P.PATIENT) if emg else P.PATIENT

                # overlays (order matters)
                if pos in old_set and cell not in (self.WALL, self.CHARGING,
                                                   self.PHARMACY, self.PATIENT):
                    col = P.PATH_OLD
                if pos in trail_set and cell not in (self.WALL, self.DOOR,
                                                     self.CHARGING, self.PHARMACY,
                                                     self.PATIENT):
                    col = P.TRAIL
                if pos in path_set and cell not in (self.WALL, self.CHARGING,
                                                    self.PHARMACY):
                    col = P.PATH_ACTIVE

                # obstacles on top
                if pos in fix: col = P.OBSTACLE_FIX
                if pos in obs: col = P.OBSTACLE_DYN

                pygame.draw.rect(surf, col, rect)

                # walls: thick border on room edges
                if cell == self.WALL:
                    pygame.draw.rect(surf, (20, 24, 40), rect, 0)

        # ── grid lines ───────────────────────────────────────────────────────
        for r in range(21):
            y = self.oy + r * CELL
            pygame.draw.line(surf, P.GRID_LINE,
                             (self.ox, y), (self.ox + GRID_PX, y), 1)
        for c in range(21):
            x = self.ox + c * CELL
            pygame.draw.line(surf, P.GRID_LINE,
                             (x, self.oy), (x, self.oy + GRID_PX), 1)

        # ── room thick borders ────────────────────────────────────────────────
        for room in gm.rooms.values():
            rs = [p[0] for p in room.cells]; cs = [p[1] for p in room.cells]
            r0,r1 = min(rs), max(rs); c0,c1 = min(cs), max(cs)
            bx = self.ox + c0*CELL; by = self.oy + r0*CELL
            bw = (c1-c0+1)*CELL;    bh = (r1-r0+1)*CELL
            pygame.draw.rect(surf, P.WALL, pygame.Rect(bx,by,bw,bh), 3)

        # ── icons & labels ───────────────────────────────────────────────────
        for r in range(20):
            for c in range(20):
                cell = gm.grid[r][c]
                pos  = (r, c)
                if pos in fix or pos in obs: continue
                if cell not in (self.CHARGING, self.PHARMACY, self.RECEPTION,
                                self.BILLING, self.PATIENT, self.DOOR): continue
                self._draw_icon(surf, cell, r, c, gm, blink, fonts)

        # ── room interior labels ──────────────────────────────────────────────
        self._draw_room_labels(surf, gm, fonts)

        # ── coordinate axis labels ────────────────────────────────────────────
        tf = fonts.get("tiny")
        if tf:
            for c in range(0, 20, 2):
                t = tf.render(str(c), True, P.TXT_DIM)
                surf.blit(t, (self.ox + c*CELL + 2, self.oy - 14))
            for r in range(0, 20, 2):
                t = tf.render(str(r), True, P.TXT_DIM)
                surf.blit(t, (self.ox - 18, self.oy + r*CELL + 2))

        # ── path dashed overlay ───────────────────────────────────────────────
        self._draw_path_line(surf, robot.active_path, P.PATH_ACTIVE, 3)
        self._draw_path_line(surf, robot.old_path, P.PATH_OLD, 2)

        # ── grid outer border ─────────────────────────────────────────────────
        pygame.draw.rect(surf, P.PANEL_BORDER,
                         pygame.Rect(self.ox, self.oy, GRID_PX, GRID_PX), 2)

        # ── robot ────────────────────────────────────────────────────────────
        self._draw_robot(surf, robot)

    def _draw_path_line(self, surf, path, color, width):
        if len(path) < 2: return
        pts = [self.cell_center(r, c) for r, c in path]
        a = (*color, 160)
        for i in range(len(pts)-1):
            x0,y0 = int(pts[i][0]),   int(pts[i][1])
            x1,y1 = int(pts[i+1][0]), int(pts[i+1][1])
            pygame.draw.line(surf, color, (x0,y0), (x1,y1), width)
            # dots
            pygame.draw.circle(surf, color, (x0,y0), width)
        pygame.draw.circle(surf, color, (int(pts[-1][0]),int(pts[-1][1])), width)

    def _draw_icon(self, surf, cell, r, c, gm, blink, fonts):
        rect = self.cell_rect(r, c)
        cx, cy = rect.centerx, rect.centery
        rs = max(4, CELL // 3)
        tf = fonts.get("tiny")

        if cell == self.CHARGING:
            pygame.draw.circle(surf, (10,12,20), (cx,cy), rs)
            pygame.draw.circle(surf, P.CHARGING,  (cx,cy), rs, 2)
            pts = [(cx,cy-rs+2),(cx+3,cy-1),(cx-1,cy-1),(cx,cy+rs-2),(cx-3,cy+1),(cx+1,cy+1)]
            if len(pts)>=3: pygame.draw.polygon(surf, P.CHARGING, pts)

        elif cell == self.PHARMACY:
            inner = rect.inflate(-5,-5)
            rrect(surf, (255,255,255), inner, 3)
            rrect(surf, P.PHARMACY, inner, 3, 2)
            pygame.draw.rect(surf, P.PHARMACY, pygame.Rect(cx-1,cy-rs,3,rs*2))
            pygame.draw.rect(surf, P.PHARMACY, pygame.Rect(cx-rs,cy-1,rs*2,3))

        elif cell == self.RECEPTION:
            inner = rect.inflate(-4,-4)
            rrect(surf, (240,250,255), inner, 3)
            rrect(surf, P.RECEPTION, inner, 3, 2)
            if tf:
                t = tf.render("Rx", True, P.RECEPTION)
                surf.blit(t, t.get_rect(center=(cx,cy)))

        elif cell == self.BILLING:
            inner = rect.inflate(-4,-4)
            rrect(surf, (255,248,235), inner, 3)
            rrect(surf, P.BILLING, inner, 3, 2)
            if tf:
                t = tf.render("$", True, P.BILLING)
                surf.blit(t, t.get_rect(center=(cx,cy)))

        elif cell == self.PATIENT:
            emg = any(rm.patient_pos==(r,c) and rm.priority=="emergency"
                      for rm in gm.rooms.values())
            col = (P.PATIENT_EMG if blink else (255,130,80)) if emg else P.PATIENT
            pygame.draw.circle(surf, col, (cx,cy), rs)
            pygame.draw.circle(surf, P.WHITE, (cx,cy), rs, 2)
            # head
            pygame.draw.circle(surf, (255,215,170), (cx,cy-rs-4), max(3,rs//2))

        elif cell == self.DOOR:
            inner = rect.inflate(-4,-4)
            rrect(surf, P.DOOR, inner, 2)

    def _draw_room_labels(self, surf, gm, fonts):
        f  = fonts.get("room"); fs = fonts.get("tiny")
        if not (f and fs): return
        for room in gm.rooms.values():
            interior = [p for p in room.floor_cells if p != room.door]
            if not interior: continue
            rs_list = sorted(interior)
            mp = rs_list[len(rs_list)//2]
            cx, cy = self.cell_center(*mp)
            cx = int(cx); cy = int(cy)
            t = f.render(room.label, True, (30,40,80))
            surf.blit(t, t.get_rect(center=(cx, cy-7)))
            pri = "Emergency: Yes" if room.priority=="emergency" else "Emergency: No"
            col = P.TXT_EMG if room.priority=="emergency" else P.TXT_DIM
            t2 = fs.render(pri, True, col)
            surf.blit(t2, t2.get_rect(center=(cx, cy+6)))

    def _draw_robot(self, surf, robot: RobotController):
        rx, ry = int(robot.px[0]), int(robot.px[1])
        r = CELL // 2 - 2

        # glow
        gsurf = pygame.Surface((r*6,r*6), pygame.SRCALPHA)
        alpha = 60 if not robot.is_paused else 100
        pygame.draw.circle(gsurf, (*P.ROBOT_RING, alpha), (r*3,r*3), r*3)
        surf.blit(gsurf, (rx-r*3, ry-r*3))

        body_col = P.ROBOT_PAUSE if robot.is_paused else P.ROBOT
        pygame.draw.circle(surf, body_col, (rx,ry), r)
        pygame.draw.circle(surf, P.WHITE,  (rx,ry), r, 3)
        pygame.draw.circle(surf, P.WHITE,  (rx,ry), 4)

        # direction arrow
        if len(robot.path_queue) > 0:
            nr, nc = robot.path_queue[0]
            tx, ty = self.cell_center(nr, nc)
            ang = math.atan2(ty-ry, tx-rx)
            ax  = rx + int(math.cos(ang)*(r-5))
            ay  = ry + int(math.sin(ang)*(r-5))
            pygame.draw.line(surf, P.WHITE, (rx,ry), (ax,ay), 2)

# ═══════════════════════════════════════════════════════════════════════════════
#  PANEL HELPERS
# ═══════════════════════════════════════════════════════════════════════════════
class PanelDraw:
    """Static helpers for drawing left/right panels."""

    @staticmethod
    def section(surf, fonts, x, y, w, title):
        r = pygame.Rect(x, y, w, 20)
        rrect(surf, P.HDR, r, 4)
        pygame.draw.rect(surf, P.HDR_LINE, pygame.Rect(x, y, 4, 20), border_radius=2)
        surf.blit(fonts["xs"].render(title, True, (160,185,255)),
                  (x + 10, y + 3))
        return y + 26

    @staticmethod
    def kv(surf, fonts, x, y, key, val, vc=None, max_w=200):
        surf.blit(fonts["sm"].render(key, True, P.TXT_DIM), (x, y))
        col = vc if vc else P.TXT
        txt = clip(fonts["sm"], str(val), max_w)
        surf.blit(fonts["sm"].render(txt, True, col), (x + 130, y))
        return y + 18

    @staticmethod
    def badge(surf, fonts, x, y, text, col):
        f   = fonts["xs"]
        tw  = f.size(text)[0]
        r   = pygame.Rect(x, y, tw + 14, 18)
        rrect(surf, col, r, 9)
        surf.blit(f.render(text, True, P.WHITE), (x + 7, y + 2))
        return x + r.width + 6


# ═══════════════════════════════════════════════════════════════════════════════
#  SPEED SLIDER
# ═══════════════════════════════════════════════════════════════════════════════
class Slider:
    def __init__(self, x, y, w):
        self.x = x; self.y = y; self.w = w
        self.val  = 0.4
        self._drag= False

    def draw(self, surf, fonts):
        # track
        rrect(surf, P.PANEL_BORDER, pygame.Rect(self.x, self.y-3, self.w, 6), 3)
        kx = self.x + int(self.val * self.w)
        rrect(surf, P.TXT_ACCENT, pygame.Rect(self.x, self.y-3, kx-self.x, 6), 3)
        # knob
        pygame.draw.circle(surf, P.TXT_ACCENT, (kx, self.y), 9)
        pygame.draw.circle(surf, P.WHITE,      (kx, self.y), 9, 2)
        f = fonts["sm"]
        surf.blit(f.render("Slow", True, P.TXT_DIM), (self.x, self.y+13))
        surf.blit(f.render("Fast", True, P.TXT_DIM), (self.x+self.w-22, self.y+13))

    def handle(self, ev):
        kx = self.x + int(self.val * self.w)
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button==1:
            if abs(ev.pos[0]-kx)<14 and abs(ev.pos[1]-self.y)<14:
                self._drag = True
        if ev.type == pygame.MOUSEBUTTONUP: self._drag = False
        if ev.type == pygame.MOUSEMOTION and self._drag:
            self.val = max(0.0, min(1.0, (ev.pos[0]-self.x)/self.w))


# ═══════════════════════════════════════════════════════════════════════════════
#  GAME  (top-level coordinator)
# ═══════════════════════════════════════════════════════════════════════════════
class Game:

    def __init__(self, gm, scheduler, deliveries):
        self.gm         = gm
        self.scheduler  = scheduler
        self.deliveries = deliveries

        self.screen = pygame.display.set_mode((WIN_W, WIN_H))
        pygame.display.set_caption(
            "Smart Medical Delivery Robot  –  Path Planning Simulation")

        self._init_fonts()
        self._init_widgets()

        # renderer
        self.renderer = GridRenderer(gm, GRID_OX, GRID_OY)

        # robot controller
        start = gm.charging_pos
        self.robot = RobotController(gm, scheduler, start)
        self.robot.px        = list(self.renderer.cell_center(*start))
        self.robot.target_px = list(self.robot.px)

        # sim meta
        self.clock       = pygame.time.Clock()
        self.pulse       = 0.0
        self.blink_tick  = 0
        self.blink_on    = True
        self.sim_t0      = None    # wall-clock start time
        self.last_path_block_check = 0  # throttle path checking

    # ── init ──────────────────────────────────────────────────────────────────

    def _init_fonts(self):
        def sf(sz, bold=False):
            for name in ("Segoe UI", "Arial", "DejaVu Sans", None):
                try: return pygame.font.SysFont(name, sz, bold=bold)
                except: pass
            return pygame.font.Font(None, sz)
        self.fonts = {
            "title": sf(17, True),
            "hd":    sf(13, True),
            "sm":    sf(11),
            "xs":    sf(10, True),
            "tiny":  sf(9),
            "room":  sf(9,  True),
        }

    def _init_widgets(self):
        lx = 10; bw = LEFT_W - 20
        self.btn_start    = Button(lx, 0, bw, 30, "▶  START SIMULATION",
                                   P.BTN_GREEN, P.BTN_GREEN_H)
        self.btn_obstacle = Button(lx, 0, bw, 30, "🧱  ADD OBSTACLE",
                                   P.BTN_GREY, P.BTN_GREY_H)
        self.btn_reset    = Button(lx, 0, bw, 30, "↺  RESET",
                                   P.BTN_GREY, P.BTN_GREY_H)
        self.btn_stop     = Button(WIN_W-185, 11, 172, 32, "■  STOP SIMULATION",
                                   P.BTN_RED, P.BTN_RED_H)
        for b in (self.btn_start, self.btn_obstacle, self.btn_reset, self.btn_stop):
            b.set_font(self.fonts["xs"])

        self.radio  = RadioGroup(10, 0, self.fonts)
        self.slider = Slider(GRID_OX + 130, GRID_OY + GRID_PX + BOT_H//2 - 8, 200)

    # ── main loop ─────────────────────────────────────────────────────────────

    def run(self):
        running = True
        while running:
            self.clock.tick(60)
            self.pulse    += 0.07
            self.blink_tick += 1
            if self.blink_tick >= 22:
                self.blink_tick = 0; self.blink_on = not self.blink_on

            # ── events ────────────────────────────────────────────────────────
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT: running = False
                if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                    running = False

                if self.btn_start.handle(ev):    self._start()
                if self.btn_stop.handle(ev):     self._stop()
                if self.btn_reset.handle(ev):    self._reset()
                if self.btn_obstacle.handle(ev): self.robot.add_smart_obstacle()
                self.radio.handle(ev)
                self.slider.handle(ev)
                # all buttons need motion for hover
                for b in (self.btn_start, self.btn_obstacle, self.btn_stop, self.btn_reset):
                    b.handle(ev)

            # ── update ────────────────────────────────────────────────────────
            self.robot.speed_frac = self.slider.val
            self.robot.update(self.renderer.cell_center)

            # ── draw ──────────────────────────────────────────────────────────
            self.screen.fill(P.BG)
            self._draw_title()
            self._draw_grid_area()
            self._draw_left()
            self._draw_right()
            self._draw_bottom()
            pygame.display.flip()

        pygame.quit()

    # ── sim control ───────────────────────────────────────────────────────────

    def _start(self):
        if self.robot.started: return
        self.scheduler.algorithm = self.radio.value
        # CRITICAL: Build waypoints before starting robot
        charging_pos = self.gm.charging_pos
        self.scheduler.build_waypoints(charging_pos)
        self.sim_t0 = time.time()
        self.robot.start(self.renderer.cell_center(*charging_pos))

    def _stop(self):
        self.robot.stop()

    def _reset(self):
        start = self.gm.charging_pos
        self.gm.obstacles.clear()
        for d in self.deliveries: d.completed = False
        for rm in self.gm.rooms.values(): rm.delivered = False
        self.robot.reset(start, self.renderer.cell_center(*start))
        self.sim_t0 = None
        # rebuild scheduler
        from scheduler import Scheduler
        self.scheduler = Scheduler(self.gm, self.deliveries, self.radio.value)
        self.robot.scheduler = self.scheduler

    # ── drawing ───────────────────────────────────────────────────────────────

    def _draw_title(self):
        pygame.draw.rect(self.screen, P.HDR,
                         pygame.Rect(0, 0, WIN_W, TOP_H))
        pygame.draw.line(self.screen, P.HDR_LINE,
                         (0, TOP_H-1), (WIN_W, TOP_H-1), 2)
        t = self.fonts["title"].render(
            "🏥  Smart Medical Delivery Robot  —  Path Planning Simulation",
            True, P.WHITE)
        self.screen.blit(t, (16, TOP_H//2 - t.get_height()//2))
        self.btn_stop.draw(self.screen)

    def _draw_grid_area(self):
        # shadow
        shadow = pygame.Rect(GRID_OX+3, GRID_OY+3, GRID_PX, GRID_PX)
        pygame.draw.rect(self.screen, (5,8,20), shadow, border_radius=4)
        self.renderer.draw(self.screen, self.robot, self.blink_on, self.fonts)

    def _draw_left(self):
        surf = self.screen
        rx   = pygame.Rect(0, TOP_H, LEFT_W, WIN_H - TOP_H)
        rrect(surf, P.PANEL, rx)
        rrect(surf, P.PANEL_BORDER, rx, width=1)

        x0 = 10; y = TOP_H + 12
        PD = PanelDraw

        # ── 1. Deliveries ─────────────────────────────────────────────────────
        y = PD.section(surf, self.fonts, x0, y, LEFT_W-20, "1.  DELIVERIES SETUP")

        # table header
        col_x = [x0, x0+52, x0+100, x0+150, x0+205]
        hdrs  = ["Room","Pat.","Emrg","Medicine","Status"]
        for i,h in enumerate(hdrs):
            surf.blit(self.fonts["tiny"].render(h, True, P.TXT_DIM), (col_x[i], y))
        y += 13
        pygame.draw.line(surf, P.PANEL_BORDER, (x0,y), (LEFT_W-10,y)); y += 5

        for d in self.deliveries:
            emg = d.priority == "emergency"
            vals = [d.label, f"P{d.room_id}",
                    "Yes" if emg else "No",
                    getattr(d,"medicine","Med"),
                    "✓ Done" if d.completed else "Pending"]
            colors = [P.TXT, P.TXT,
                      P.TXT_EMG if emg else P.TXT_OK,
                      P.TXT,
                      P.TXT_OK if d.completed else P.TXT_DIM]
            for i,(v,c) in enumerate(zip(vals,colors)):
                surf.blit(self.fonts["tiny"].render(clip(self.fonts["tiny"],v,48),
                                                    True, c), (col_x[i], y))
            y += 15
        y += 8

        # ── 2. Algorithm ──────────────────────────────────────────────────────
        y = PD.section(surf, self.fonts, x0, y, LEFT_W-20, "2.  ALGORITHM SELECTION")
        self.radio.x = x0; self.radio.y = y
        self.radio.draw(surf)
        y += len(RadioGroup.LABELS)*26 + 8

        # ── 3. Controls ───────────────────────────────────────────────────────
        y = PD.section(surf, self.fonts, x0, y, LEFT_W-20, "3.  SIMULATION CONTROLS")
        bw = LEFT_W - 20
        self.btn_start.r    = pygame.Rect(x0, y, bw, 30); y += 36
        self.btn_obstacle.r = pygame.Rect(x0, y, bw, 30); y += 36
        self.btn_reset.r    = pygame.Rect(x0, y, bw, 30); y += 40
        self.btn_start.draw(surf, disabled=self.robot.started)
        self.btn_obstacle.draw(surf)
        self.btn_reset.draw(surf)

        # ── 4. Legend ─────────────────────────────────────────────────────────
        y = PD.section(surf, self.fonts, x0, y, LEFT_W-20, "4.  LEGEND")
        entries = [
            (P.CHARGING,    "Charging Station (Start/End)"),
            (P.PHARMACY,    "Pharmacy (Medicine Pickup)"),
            (P.PATIENT,     "Patient (Delivery Target)"),
            (P.DOOR,        "Door  (Entry / Exit)"),
            (P.RECEPTION,   "Reception Desk"),
            (P.BILLING,     "Billing Counter"),
            (P.WALL,        "Wall"),
            (P.OBSTACLE_FIX,"Fixed Obstacle (Corridor)"),
            (P.OBSTACLE_DYN,"Dynamic Obstacle"),
            (P.PATH_ACTIVE, "Active Path"),
            (P.TRAIL,       "Robot Trail"),
            (P.ROBOT,       "Robot"),
        ]
        for col, lbl in entries:
            if y + 14 > WIN_H - 6: break
            pygame.draw.rect(surf, col, pygame.Rect(x0, y+1, 13, 12))
            pygame.draw.rect(surf, P.PANEL_BORDER, pygame.Rect(x0,y+1,13,12),1)
            surf.blit(self.fonts["tiny"].render(lbl, True, P.TXT), (x0+17, y+1))
            y += 15

    def _draw_right(self):
        surf = self.screen
        rx0  = GRID_OX + GRID_PX + PAD
        ry   = TOP_H
        rrect(surf, P.PANEL,
              pygame.Rect(rx0, ry, RIGHT_W, WIN_H - ry))
        rrect(surf, P.PANEL_BORDER,
              pygame.Rect(rx0, ry, RIGHT_W, WIN_H - ry), width=1)

        x0 = rx0 + 10; y = ry + 12
        PD = PanelDraw

        # ── Delivery Sequence ─────────────────────────────────────────────────
        y = PD.section(surf, self.fonts, x0, y, RIGHT_W-20,
                       "DELIVERY SEQUENCE  (Priority Based)")
        nums = ["①","②","③","④","⑤","⑥"]
        for i, task in enumerate(self.scheduler.tasks):
            emg = task.priority == "emergency"
            bg  = (60,20,20)   if emg else (20,50,30)
            bc  = P.TXT_EMG    if emg else P.TXT_OK
            pygame.draw.rect(surf, bg, pygame.Rect(x0,y,RIGHT_W-20,20), border_radius=4)
            n = nums[i] if i < len(nums) else f"{i+1}."
            surf.blit(self.fonts["sm"].render(n, True, bc), (x0+4, y+3))
            lbl = f"{task.label}  — {'Emergency' if emg else 'Normal'}"
            surf.blit(self.fonts["sm"].render(clip(self.fonts["sm"],lbl,185), True, bc),
                      (x0+24, y+3))
            if task.completed:
                surf.blit(self.fonts["sm"].render("✓", True, P.TXT_OK),
                          (x0+RIGHT_W-34, y+3))
            y += 24
        y += 6

        # ── Current Status ────────────────────────────────────────────────────
        y = PD.section(surf, self.fonts, x0, y, RIGHT_W-20, "CURRENT STATUS")
        s   = self.robot.status
        kv  = PD.kv

        alg_disp = s.get("algorithm", self.scheduler.algorithm)
        if alg_disp == "Hybrid" and self.robot.mode_label:
            alg_disp = f"Hybrid [{self.robot.mode_label}]"

        elapsed = (time.time() - self.sim_t0) if self.sim_t0 else 0.0
        pri = s.get("priority", "-")

        y = kv(surf,self.fonts,x0,y,"Delivering to:",
               s.get("target","--"), max_w=160)
        y = kv(surf,self.fonts,x0,y,"Algorithm:",
               clip(self.fonts["sm"],alg_disp,165), P.TXT_ACCENT, max_w=165)
        y = kv(surf,self.fonts,x0,y,"Path Length:",
               f"{s.get('path_length',0)} steps")
        y = kv(surf,self.fonts,x0,y,"Time Elapsed:",
               f"{elapsed:.1f} s")
        y = kv(surf,self.fonts,x0,y,"Exec Time:",
               f"{s.get('exec_time',0.0):.3f} ms")
        y = kv(surf,self.fonts,x0,y,"Nodes Explored:",
               s.get("nodes",0))
        y = kv(surf,self.fonts,x0,y,"Priority:",
               pri.capitalize() if pri!="-" else "--",
               P.TXT_EMG if pri=="emergency" else
               (P.TXT_OK if pri=="normal" else P.TXT_DIM))

        # Pause indicator
        if self.robot.is_paused:
            surf.blit(self.fonts["sm"].render(
                "⏸  REROUTING…", True, P.TXT_WARN), (x0, y)); y += 18
        elif not self.robot.started:
            surf.blit(self.fonts["sm"].render(
                "Press ▶ Start", True, P.TXT_DIM), (x0, y)); y += 18
        elif self.scheduler.is_done():
            surf.blit(self.fonts["sm"].render(
                "✓  All deliveries complete!", True, P.TXT_OK), (x0, y)); y += 18
        y += 4

        # Hybrid mode badges
        if self.robot.mode_label and "→" in self.robot.mode_label:
            bx = x0
            for m in self.robot.mode_label.split(" → "):
                mc = {"Greedy":(160,100,10),"A*":(30,90,180),
                      "Dijkstra":(100,20,160)}.get(m, P.HDR)
                bx = PD.badge(surf, self.fonts, bx, y, m, mc)
            y += 24

        pygame.draw.line(surf, P.PANEL_BORDER, (x0,y),(rx0+RIGHT_W-10,y)); y+=8

        # ── Algorithm Comparison ──────────────────────────────────────────────
        y = PD.section(surf, self.fonts, x0, y, RIGHT_W-20,
                       "ALGORITHM COMPARISON")
        cw = [100, 72, 72]
        for i,h in enumerate(["Algorithm","Path Steps","Time (ms)"]):
            surf.blit(self.fonts["tiny"].render(h, True, P.TXT_DIM),
                      (x0+sum(cw[:i]), y))
        y += 13
        pygame.draw.line(surf,P.PANEL_BORDER,(x0,y),(rx0+RIGHT_W-10,y)); y+=4

        comp = self.scheduler.algo_comparison
        used = self.scheduler.algorithm
        for alg in ["A*","Dijkstra","Greedy BFS","Hybrid"]:
            d2 = comp.get(alg,{})
            is_u = alg == used
            if is_u: rrect(surf,(30,50,100), pygame.Rect(x0,y,RIGHT_W-20,17),3)
            tc = P.TXT_ACCENT if is_u else P.TXT
            vals = [alg, str(d2.get("path_len","--")),
                    f"{d2.get('time',0):.2f}"]
            for i,v in enumerate(vals):
                surf.blit(self.fonts["tiny"].render(v, True, tc),
                          (x0+sum(cw[:i]),y+2))
            if is_u:
                surf.blit(self.fonts["tiny"].render("◀ used", True, P.TXT_ACCENT),
                          (x0+244, y+2))
            y += 18
        y += 8

        # ── Dynamic Obstacle Log ──────────────────────────────────────────────
        y = PD.section(surf, self.fonts, x0, y, RIGHT_W-20,
                       f"DYNAMIC OBSTACLES  ({len(self.gm.obstacles)})")
        if not self.robot.obs_log:
            surf.blit(self.fonts["tiny"].render("None added yet.", True, P.TXT_DIM),
                      (x0, y)); y += 14
        for i,(pos,ts) in enumerate(self.robot.obs_log[-7:], 1):
            surf.blit(self.fonts["tiny"].render(
                f"{i}.  {pos}    {ts}", True, P.TXT), (x0, y)); y += 14

        # ── Delivered counter ─────────────────────────────────────────────────
        if y + 40 < WIN_H - 10:
            done  = sum(1 for d in self.deliveries if d.completed)
            total = len(self.deliveries)
            y = max(y, WIN_H - 50)
            bar_w = RIGHT_W - 20
            frac  = done/total if total else 0
            pygame.draw.rect(surf, P.PANEL_BORDER, pygame.Rect(x0,y,bar_w,14), border_radius=7)
            if frac > 0:
                pygame.draw.rect(surf, P.TXT_OK,
                                 pygame.Rect(x0,y,int(bar_w*frac),14), border_radius=7)
            surf.blit(self.fonts["tiny"].render(
                f"Delivered: {done}/{total}", True, P.TXT), (x0, y+18))

    def _draw_bottom(self):
        surf = self.screen
        by   = GRID_OY + GRID_PX
        bh   = WIN_H - by
        rrect(surf, P.PANEL, pygame.Rect(GRID_OX, by, GRID_PX, bh))
        rrect(surf, P.PANEL_BORDER,
              pygame.Rect(GRID_OX, by, GRID_PX, bh), width=1)

        cx = GRID_OX + 10
        cy = by + bh//2

        # Speed label
        surf.blit(self.fonts["sm"].render("Simulation Speed:", True, P.TXT),
                  (cx, cy-8))

        # Slider
        self.slider.x = GRID_OX + 150
        self.slider.y = cy
        self.slider.draw(surf, self.fonts)

        # Status message
        if self.scheduler.is_done():
            msg = "✓  All deliveries complete! Robot returned to Charging Station."
            col = P.TXT_OK
        elif self.robot.is_paused:
            msg = "⏸  Obstacle detected — recomputing path…"
            col = P.TXT_WARN
        elif self.robot.running:
            wp  = self.scheduler.get_next_waypoint()
            msg = f"→  Robot heading to: {wp['label']}" if wp else "→  Returning…"
            col = P.TXT
        else:
            msg = ("Robot started from Charging Station → Pharmacy → Deliveries → "
                   "Returning to Charging Station")
            col = P.TXT_DIM
        surf.blit(self.fonts["sm"].render(msg, True, col),
                  (GRID_OX + 10, GRID_OY + GRID_PX + bh - 18))
