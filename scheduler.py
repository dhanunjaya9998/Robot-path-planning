"""
scheduler.py  –  Priority-based delivery scheduler
"""
import logging
from algorithms import compute_path, run_all_algorithms, get_algorithm_log, clear_algorithm_log

log = logging.getLogger("robot_path_planning.scheduler")

class DeliveryTask:
    def __init__(self, room_id, priority, label, medicine="Medicine"):
        self.room_id   = room_id
        self.priority  = priority   # "emergency" | "normal"
        self.label     = label
        self.medicine  = medicine
        self.completed = False

class Scheduler:
    def __init__(self, gm, deliveries, algorithm="Hybrid"):
        self.gm        = gm
        self.algorithm = algorithm
        self.tasks     = sorted(deliveries,
                                key=lambda t: 0 if t.priority == "emergency" else 1)
        self.phase          = "idle"
        self.current_task   = None
        self.path_length    = 0
        self.exec_time      = 0.0
        self.nodes_explored = 0
        self.mode_log       = []
        self.algo_comparison= {}
        self._waypoints     = []
        self._wp_index      = 0

    # ── waypoint sequencing ───────────────────────────────────────────────────

    def build_waypoints(self, robot_pos):
        gm = self.gm
        self._waypoints = [
            {"pos": gm.pharmacy_pos, "label": "Pharmacy",
             "room_id": None, "task": None}
        ]
        for task in self.tasks:
            room = gm.rooms[task.room_id]
            self._waypoints += [
                {"pos": room.door,        "label": f"{room.label} Door",
                 "room_id": task.room_id, "task": task, "sub": "to_door"},
                {"pos": room.patient_pos, "label": f"{room.label} Patient",
                 "room_id": task.room_id, "task": task, "sub": "to_patient"},
                {"pos": room.door,        "label": f"{room.label} Exit",
                 "room_id": task.room_id, "task": task, "sub": "exit_door"},
            ]
        self._waypoints.append(
            {"pos": gm.charging_pos, "label": "Charging Station",
             "room_id": None, "task": None}
        )
        self._wp_index = 0
        self.phase = "running"

    def get_next_waypoint(self):
        if self._wp_index < len(self._waypoints):
            return self._waypoints[self._wp_index]
        return None

    def advance_waypoint(self):
        wp = self._waypoints[self._wp_index]
        if wp.get("sub") == "exit_door" and wp.get("task"):
            wp["task"].completed = True
        self._wp_index += 1
        if self._wp_index >= len(self._waypoints):
            self.phase = "done"

    # ── path computation ──────────────────────────────────────────────────────

    def compute_next_path(self, robot_pos):
        wp = self.get_next_waypoint()
        if wp is None: return [], 0, 0.0
        goal    = wp["pos"]
        room_id = wp.get("room_id")
        
        # Clear the algorithm log before computing a new path
        clear_algorithm_log()
        
        # Get priority from current task for hybrid algorithm
        priority = "normal"
        if self.current_task and self.current_task.priority == "emergency":
            priority = "emergency"
        elif wp.get("task") and wp["task"].priority == "emergency":
            priority = "emergency"
        
        log.debug("Target: %s  room_id: %s", goal, room_id)
        
        # Pass priority to compute_path for hybrid algorithm support
        path, dist, t, nodes, mode = compute_path(
            self.algorithm, self.gm, robot_pos, goal, room_id, priority)
        
        # Get the algorithm selection log from the hybrid function
        if self.algorithm == "Hybrid":
            self.mode_log = get_algorithm_log()  # This gets the log as a list
        else:
            self.mode_log = mode  # For other algorithms, use the returned mode
        
        self.path_length    = len(path) - 1 if len(path) > 1 else 0
        self.exec_time      = t
        self.nodes_explored = nodes
        self.current_task   = wp.get("task")
        self.algo_comparison = run_all_algorithms(self.gm, robot_pos, goal, room_id)
        return path, dist, t

    def recompute_path(self, robot_pos):
        return self.compute_next_path(robot_pos)

    def is_done(self):
        return self.phase == "done"

    def get_status(self):
        wp   = self.get_next_waypoint()
        task = wp.get("task") if wp else None
        return {
            "target":     wp["label"] if wp else "Done",
            "priority":   task.priority if task else "-",
            "algorithm":  self.algorithm,
            "path_length":self.path_length,
            "exec_time":  self.exec_time,
            "nodes":      self.nodes_explored,
            "mode_log":   self.mode_log,
        }
