"""
multi_robot_demo.py – Visual demo of the collision-free multi-robot fleet.

Plans 4 robots simultaneously (one per priority room) using FleetCoordinator
(cooperative space-time A*), verifies the fleet plan is 100% collision-free,
then renders a lightweight top-down animation of all 4 robots moving through
the hospital at once, saving snapshot frames to demo_frames/.

Usage:
    python multi_robot_demo.py
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from map import GridMap, WALL, DOOR, ROOM_FLOOR, CHARGING, PHARMACY, PATIENT, RECEPTION, BILLING
from multi_robot import FleetCoordinator
from logging_config import setup_logging

CELL = 28
GRID_PX = CELL * 20
MARGIN = 20
PANEL_H = 60

COLORS = {
    "bg": (13, 18, 35),
    "grid_bg": (248, 250, 255),
    "grid_line": (210, 218, 232),
    "wall": (28, 32, 50),
    "room_floor": (225, 235, 252),
    "door": (30, 190, 80),
    "charging": (35, 200, 120),
    "pharmacy": (215, 185, 25),
    "patient": (210, 45, 45),
    "reception": (60, 175, 225),
    "billing": (230, 130, 30),
    "fixed_obstacle": (80, 90, 115),
    "text": (230, 235, 250),
}

ROBOT_COLORS = [
    (35, 115, 250),   # blue
    (255, 100, 30),   # orange
    (40, 200, 140),   # teal-green
    (230, 60, 200),   # magenta
]

ROBOT_PATH_COLORS = [
    (150, 190, 250),
    (255, 190, 150),
    (170, 235, 210),
    (240, 170, 230),
]


def draw_grid(surf, gm, ox, oy, font):
    for r in range(20):
        for c in range(20):
            x, y = ox + c * CELL, oy + r * CELL
            cell = gm.grid[r][c]
            color = COLORS["grid_bg"]
            if cell == WALL:
                color = COLORS["wall"]
            elif cell == ROOM_FLOOR:
                color = COLORS["room_floor"]
            elif cell == DOOR:
                color = COLORS["door"]
            elif cell == CHARGING:
                color = COLORS["charging"]
            elif cell == PHARMACY:
                color = COLORS["pharmacy"]
            elif cell == PATIENT:
                color = COLORS["patient"]
            elif cell == RECEPTION:
                color = COLORS["reception"]
            elif cell == BILLING:
                color = COLORS["billing"]
            if (r, c) in gm.fixed_obstacles:
                color = COLORS["fixed_obstacle"]
            pygame.draw.rect(surf, color, (x, y, CELL, CELL))
            pygame.draw.rect(surf, COLORS["grid_line"], (x, y, CELL, CELL), 1)

    for room in gm.rooms.values():
        r, c = room.door
        label = font.render(room.label, True, (60, 70, 100))
        surf.blit(label, (ox + c * CELL - 10, oy + r * CELL - 18))


def draw_path(surf, path, color, ox, oy, width=4):
    if len(path) < 2:
        return
    pts = [(ox + c * CELL + CELL // 2, oy + r * CELL + CELL // 2) for r, c in path]
    pygame.draw.lines(surf, color, False, pts, width)


def draw_robot(surf, pos, color, ox, oy, label_font, robot_id):
    r, c = pos
    cx, cy = ox + c * CELL + CELL // 2, oy + r * CELL + CELL // 2
    pygame.draw.circle(surf, color, (cx, cy), CELL // 2 - 3)
    pygame.draw.circle(surf, (255, 255, 255), (cx, cy), CELL // 2 - 3, 2)
    label = label_font.render(str(robot_id), True, (255, 255, 255))
    surf.blit(label, (cx - label.get_width() // 2, cy - label.get_height() // 2))


def main():
    setup_logging()
    pygame.init()
    gm = GridMap()
    fc = FleetCoordinator(gm)

    # Robot 1: emergency delivery to Room 3
    # Robots 2-4: normal deliveries to Rooms 1, 5, 6
    fleet_plan = [
        (1, [(gm.pharmacy_pos, None, "Pharmacy"), (gm.rooms[3].door, 3, "Room 3 (Emergency)")]),
        (2, [(gm.pharmacy_pos, None, "Pharmacy"), (gm.rooms[1].door, 1, "Room 1")]),
        (3, [(gm.pharmacy_pos, None, "Pharmacy"), (gm.rooms[5].door, 5, "Room 5")]),
        (4, [(gm.pharmacy_pos, None, "Pharmacy"), (gm.rooms[6].door, 6, "Room 6")]),
    ]

    for robot_id, legs in fleet_plan:
        wps = [{"pos": pos, "room_id": rid, "label": label} for pos, rid, label in legs]
        fc.plan_robot(robot_id, gm.charging_pos, wps)

    conflicts = fc.verify_collision_free()
    print(f"Planned {len(fleet_plan)} robots.")
    print(f"Fleet makespan: {fc.makespan()} timesteps")
    for rid, plan in fc.plans.items():
        print(f"  Robot {rid}: {len(plan.full_path)} steps, "
              f"departs t={plan.start_time}, {plan.total_nodes} nodes explored")
    print(f"Collision check: {'PASSED - zero conflicts' if not conflicts else conflicts}")

    win_w = GRID_PX + 2 * MARGIN
    win_h = GRID_PX + 2 * MARGIN + PANEL_H
    screen = pygame.display.set_mode((win_w, win_h))
    font = pygame.font.SysFont("Arial", 11, bold=True)
    label_font = pygame.font.SysFont("Arial", 12, bold=True)
    title_font = pygame.font.SysFont("Arial", 15, bold=True)

    ox, oy = MARGIN, MARGIN

    os.makedirs("demo_frames", exist_ok=True)
    makespan = fc.makespan()
    snapshot_times = sorted(set([0, makespan // 3, (2 * makespan) // 3, makespan - 1]))

    for frame_i, t in enumerate(snapshot_times):
        screen.fill(COLORS["bg"])
        draw_grid(screen, gm, ox, oy, font)

        for i, (robot_id, _) in enumerate(fleet_plan):
            plan = fc.plans[robot_id]
            color = ROBOT_PATH_COLORS[i % len(ROBOT_PATH_COLORS)]
            # only draw the remaining (not-yet-walked) portion of the path
            local_t = max(0, t - plan.start_time)
            remaining = plan.full_path[local_t:]
            draw_path(screen, remaining, color, ox, oy)

        for i, (robot_id, _) in enumerate(fleet_plan):
            pos = fc.position_at(robot_id, t)
            color = ROBOT_COLORS[i % len(ROBOT_COLORS)]
            draw_robot(screen, pos, color, ox, oy, label_font, robot_id)

        title = title_font.render(
            f"4-Robot Fleet — Collision-Free Delivery  |  t = {t}  |  "
            f"{'ALL CLEAR: 0 collisions' if not conflicts else 'CONFLICT DETECTED'}",
            True, COLORS["text"],
        )
        screen.blit(title, (MARGIN, oy + GRID_PX + 12))
        legend_y = oy + GRID_PX + 34
        for i, (robot_id, legs) in enumerate(fleet_plan):
            dest = legs[-1][2]
            txt = font.render(f"Robot {robot_id} -> {dest}", True, ROBOT_COLORS[i])
            screen.blit(txt, (MARGIN + i * 160, legend_y))

        pygame.display.flip()
        out_path = f"demo_frames/frame_{frame_i}_t{t}.png"
        pygame.image.save(screen, out_path)
        print(f"Saved {out_path}")

    pygame.quit()


if __name__ == "__main__":
    main()
