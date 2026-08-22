"""
main.py  –  Hospital Robot Delivery Dashboard
"""
import sys, pygame
from map import GridMap
from scheduler import Scheduler, DeliveryTask
from ui_pygame import Game
from logging_config import setup_logging

MEDICINES = ["Painkiller","Antibiotic","Vaccine","Insulin","Cough Syrup","Vitamin"]

def get_input(gm):
    print("\n" + "="*56)
    print("   HOSPITAL ROBOT DELIVERY DASHBOARD  –  SETUP")
    print("="*56)
    print("\nRooms:")
    for rid, room in gm.rooms.items():
        print(f"  [{rid}]  {room.label}")

    print("\nWhich rooms need delivery? ('all' or e.g. '1 3 5'): ", end="")
    raw = input().strip()
    ids = list(gm.rooms.keys()) if raw.lower() == "all" else \
          [int(x) for x in raw.split() if x.isdigit() and int(x) in gm.rooms]
    if not ids: ids = list(gm.rooms.keys())

    deliveries = []
    for i, rid in enumerate(ids):
        room = gm.rooms[rid]
        print(f"\n  [{room.label}]  Emergency? (y/n): ", end="")
        pri = "emergency" if input().strip().lower() in ("y","yes") else "normal"
        room.priority = pri
        deliveries.append(DeliveryTask(rid, pri, room.label, MEDICINES[i%len(MEDICINES)]))

    print("\nAlgorithm:  1) A*  2) Dijkstra  3) Greedy BFS  4) Hybrid (default)")
    print("Choice: ", end="")
    try:    ch = int(input().strip()) - 1
    except: ch = 3
    alg = ["A*","Dijkstra","Greedy BFS","Hybrid"][ch if 0<=ch<4 else 3]

    print(f"\n✓  {alg}  |  Rooms: {[d.label for d in deliveries]}")
    print(f"✓  Emergency: {[d.label for d in deliveries if d.priority=='emergency']}")
    print("\nLaunching dashboard…\n")
    return deliveries, alg

def main():
    setup_logging()
    gm = GridMap()
    deliveries, alg = get_input(gm)
    sch = Scheduler(gm, deliveries, alg)
    pygame.init()
    Game(gm, sch, deliveries).run()

if __name__ == "__main__":
    main()
