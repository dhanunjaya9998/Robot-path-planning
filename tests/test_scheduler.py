import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from map import GridMap
from scheduler import Scheduler, DeliveryTask


@pytest.fixture
def gm():
    return GridMap()


def make_deliveries(gm, emergency_rooms=(3,)):
    tasks = []
    for rid, room in gm.rooms.items():
        pri = "emergency" if rid in emergency_rooms else "normal"
        room.priority = pri
        tasks.append(DeliveryTask(rid, pri, room.label, "Test Medicine"))
    return tasks


def test_emergency_tasks_sorted_first(gm):
    deliveries = make_deliveries(gm, emergency_rooms=(5,))
    sch = Scheduler(gm, deliveries, "A*")
    assert sch.tasks[0].room_id == 5
    assert sch.tasks[0].priority == "emergency"


def test_multiple_emergencies_all_come_before_normal(gm):
    deliveries = make_deliveries(gm, emergency_rooms=(2, 4))
    sch = Scheduler(gm, deliveries, "A*")
    priorities = [t.priority for t in sch.tasks]
    first_normal_idx = priorities.index("normal")
    assert all(p == "emergency" for p in priorities[:first_normal_idx])


def test_build_waypoints_starts_with_pharmacy_and_ends_at_charging(gm):
    deliveries = make_deliveries(gm)
    sch = Scheduler(gm, deliveries, "A*")
    sch.build_waypoints(gm.charging_pos)
    assert sch._waypoints[0]["label"] == "Pharmacy"
    assert sch._waypoints[-1]["label"] == "Charging Station"


def test_build_waypoints_has_three_stops_per_room(gm):
    deliveries = make_deliveries(gm)
    sch = Scheduler(gm, deliveries, "A*")
    sch.build_waypoints(gm.charging_pos)
    # pharmacy(1) + 6 rooms * 3 stops each + charging(1) = 20
    assert len(sch._waypoints) == 1 + 6 * 3 + 1


def test_advance_waypoint_marks_task_completed_on_exit(gm):
    deliveries = make_deliveries(gm, emergency_rooms=())
    sch = Scheduler(gm, deliveries, "A*")
    sch.build_waypoints(gm.charging_pos)
    for wp in sch._waypoints:
        if wp.get("task"):
            assert wp["task"].completed is False
    # walk through all waypoints for the first task's 3 stops + pharmacy
    while True:
        wp = sch.get_next_waypoint()
        if wp is None:
            break
        sch.advance_waypoint()
        if wp.get("sub") == "exit_door":
            assert wp["task"].completed is True
            break


def test_compute_next_path_updates_status(gm):
    deliveries = make_deliveries(gm, emergency_rooms=())
    sch = Scheduler(gm, deliveries, "Hybrid")
    sch.build_waypoints(gm.charging_pos)
    path, dist, t = sch.compute_next_path(gm.charging_pos)
    assert path
    status = sch.get_status()
    assert status["algorithm"] == "Hybrid"
    assert status["path_length"] >= 0
    assert isinstance(status["mode_log"], list)


def test_is_done_false_until_all_waypoints_consumed(gm):
    deliveries = make_deliveries(gm, emergency_rooms=())
    sch = Scheduler(gm, deliveries, "A*")
    sch.build_waypoints(gm.charging_pos)
    assert not sch.is_done()
    for _ in range(len(sch._waypoints)):
        sch.advance_waypoint()
    assert sch.is_done()
