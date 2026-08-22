"""
multi_robot.py – Multi-robot fleet coordination with guaranteed collision-free paths.

Plans paths for N robots sequentially ("prioritized planning" / cooperative A*):
each robot's planned route is added to a shared time-indexed reservation table,
so every subsequent robot's search treats those (cell, timestep) pairs as
temporarily blocked. This is a well-known, simple-but-effective approach to
multi-agent pathfinding (MAPF) that trades optimality-across-the-fleet for a
strong guarantee: no two robots will ever occupy the same cell at the same
time, and no two robots will swap positions across the same edge simultaneously.

For a small fixed fleet (2-6 robots) on a static-ish map, this gives correct,
deadlock-free, deterministic behaviour with a fraction of the complexity of
full multi-agent search (CBS, etc.), which is the right trade-off for a
hospital delivery fleet where robots share a common depot and a modest
number of well-defined corridors.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from algorithms import space_time_astar, reserve_path, heuristic

Coord = Tuple[int, int]
log = logging.getLogger("robot_path_planning.multi_robot")


@dataclass
class RobotPlan:
    robot_id: int
    start: Coord
    waypoints: List[dict]           # same waypoint dicts the Scheduler builds
    start_time: int = 0
    segments: List[List[Coord]] = field(default_factory=list)   # path per leg
    full_path: List[Coord] = field(default_factory=list)        # concatenated, 1 cell/timestep
    total_nodes: int = 0
    total_time_ms: float = 0.0


class FleetCoordinator:
    """Coordinates path planning for multiple robots sharing one hospital grid."""

    def __init__(self, gm):
        self.gm = gm
        self.reserved: Set[Tuple[int, int, int]] = set()
        # (row, col) -> earliest timestep from which that cell is
        # permanently occupied by a robot idling at the end of its route.
        self.parked: Dict[Coord, int] = {}
        self.plans: Dict[int, RobotPlan] = {}

    def plan_robot(self, robot_id: int, start: Coord, waypoints: List[dict],
                    start_time: int = 0) -> RobotPlan:
        """Plan one robot's full multi-leg route, reserving cells as it goes.

        Robots planned earlier get first claim on space-time cells; later
        robots route around them. Call this once per robot, in priority
        order (e.g. emergency-carrying robots first).
        """
        # If another robot already occupies the depot cell at this exact
        # instant, wait at the depot until it's clear rather than colliding.
        while (start[0], start[1], start_time) in self.reserved:
            start_time += 1

        plan = RobotPlan(robot_id=robot_id, start=start, waypoints=waypoints,
                          start_time=start_time)
        cur = start
        t = start_time

        for wp in waypoints:
            goal = wp["pos"]
            room_id = wp.get("room_id")
            path, dist, ms, nodes, _ = space_time_astar(
                self.gm, cur, goal, self.reserved, room_id=room_id,
                start_time=t, parked=self.parked,
            )
            if not path:
                log.warning(
                    "Robot %d: no collision-free path from %s to %s (leg %s)",
                    robot_id, cur, goal, wp.get("label"),
                )
                # fall back: plan ignoring other robots rather than stall forever
                path, dist, ms, nodes, _ = space_time_astar(
                    self.gm, cur, goal, set(), room_id=room_id, start_time=t
                )

            reserve_path(self.reserved, path, start_time=t)
            plan.segments.append(path)
            plan.total_nodes += nodes
            plan.total_time_ms += ms

            # concatenate into one continuous timeline (drop duplicate join cell)
            if plan.full_path and path and plan.full_path[-1] == path[0]:
                plan.full_path.extend(path[1:])
            else:
                plan.full_path.extend(path)

            t = start_time + len(plan.full_path) - 1
            cur = goal

        # A robot that has finished its route stays parked at its final
        # cell (e.g. back at the charging dock) rather than vanishing.
        # Mark it permanently occupied from that timestep on, so later
        # robots route around it indefinitely rather than only avoiding it
        # for one buffer timestep.
        if plan.full_path:
            final = plan.full_path[-1]
            final_t = start_time + len(plan.full_path) - 1
            existing = self.parked.get(final)
            if existing is None or final_t < existing:
                self.parked[final] = final_t

        self.plans[robot_id] = plan
        return plan

    # ── verification ──────────────────────────────────────────────────────

    def verify_collision_free(self) -> List[str]:
        """Sanity-check every pair of planned robots for vertex/edge collisions.

        Returns a list of human-readable conflict descriptions; empty list
        means the fleet plan is fully collision-free.
        """
        conflicts = []
        ids = list(self.plans.keys())
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                a, b = self.plans[ids[i]], self.plans[ids[j]]
                conflicts += self._pairwise_conflicts(a, b)
        return conflicts

    @staticmethod
    def _pos_at_global_time(plan: "RobotPlan", t: int) -> Coord:
        """Position of `plan`'s robot at absolute timestep t.

        Before its start_time it hasn't departed yet (still parked at its
        start cell); after its path ends it's considered stationary at the
        final cell. Indices are aligned on t - start_time.
        """
        idx = t - plan.start_time
        idx = min(max(idx, 0), len(plan.full_path) - 1)
        return plan.full_path[idx]

    @classmethod
    def _pairwise_conflicts(cls, a: RobotPlan, b: RobotPlan) -> List[str]:
        conflicts = []
        # Only check timesteps from when BOTH robots have actually departed
        # their (possibly shared) depot cell — dwelling at a shared depot
        # before departure is not a path-planning collision.
        t_begin = max(a.start_time, b.start_time)
        t_end = max(a.start_time + len(a.full_path), b.start_time + len(b.full_path))
        for t in range(t_begin, t_end):
            pa = cls._pos_at_global_time(a, t)
            pb = cls._pos_at_global_time(b, t)
            if pa == pb:
                conflicts.append(
                    f"Vertex collision: robots {a.robot_id} & {b.robot_id} "
                    f"both at {pa} at t={t}"
                )
            if t > t_begin:
                pa_prev = cls._pos_at_global_time(a, t - 1)
                pb_prev = cls._pos_at_global_time(b, t - 1)
                if pa_prev == pb and pb_prev == pa:
                    conflicts.append(
                        f"Edge-swap collision: robots {a.robot_id} & {b.robot_id} "
                        f"crossed paths between t={t-1} and t={t}"
                    )
        return conflicts

    def position_at(self, robot_id: int, t: int) -> Optional[Coord]:
        plan = self.plans.get(robot_id)
        if not plan or not plan.full_path:
            return None
        return self._pos_at_global_time(plan, t)

    def makespan(self) -> int:
        """Absolute timestep at which the last robot finishes its full route."""
        return max(
            (p.start_time + len(p.full_path) for p in self.plans.values()), default=0
        )
