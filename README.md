# Smart Medical Delivery Robot — Multi-Agent Path Planning Simulation

A hospital delivery robot simulation that plans, benchmarks, and visualizes four
pathfinding algorithms — **A\***, **Dijkstra**, **Greedy Best-First Search**, and a
custom **Hybrid** search — then extends the single-robot case to a **collision-free
multi-robot fleet** using cooperative space-time A*.

Built in Python with Pygame for real-time visualization, pytest for correctness
(96% coverage), and matplotlib for empirical algorithm benchmarking.

![Dashboard overview](assets/dashboard_overview.png)

---

## Why this project exists

Real path-planning systems face a genuine trade-off: **optimal ≠ fast**, and
**fast ≠ safe when multiple agents share space**. This project doesn't just
implement four textbook algorithms — it demonstrates that trade-off with real
numbers, and then solves the harder problem most single-robot demos skip:
what happens when more than one robot needs the same corridor at the same time.

## Features

- **Four single-agent search algorithms** (A*, Dijkstra, Greedy BFS, and a
  custom priority-aware Hybrid) computing live paths across a modeled hospital floor.
- **Priority-based scheduling** — emergency deliveries are served first and
  routed with a stricter optimality guarantee than routine deliveries.
- **Collision-free multi-robot coordination** — a fleet of robots plans
  simultaneously using cooperative space-time A* with a shared reservation
  table, verified to produce zero vertex or edge-swap collisions.
- **Data-driven hospital layout** — the floor plan lives in
  `config/hospital_layout.json`, not hardcoded Python.
- **Empirical benchmarking** — 300+ randomized trials per algorithm, with
  generated comparison charts (nodes explored, execution time, path cost).
- **42 automated tests, 96% coverage** — including regression tests for two
  real bugs found during development (see [Engineering Notes](#engineering-notes)).
- **Structured logging** instead of scattered debug `print()` calls.
- **CI pipeline** (GitHub Actions) running the full test suite across
  Python 3.10–3.12 and generating benchmark artifacts on every push.

---

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────────┐
│   map.py    │────▶│ algorithms.py│────▶│  scheduler.py    │
│ Grid, rooms,│     │ A*, Dijkstra,│     │ Priority queue,  │
│ obstacles,  │     │ Greedy, Hy-  │     │ waypoint         │
│ cell costs  │     │ brid, Space- │     │ sequencing       │
│             │     │ Time A*      │     │                  │
└─────────────┘     └──────────────┘     └────────┬─────────┘
                             │                     │
                             ▼                     ▼
                     ┌──────────────┐     ┌─────────────────┐
                     │multi_robot.py│     │  ui_pygame.py    │
                     │ FleetCoordi- │     │ Real-time dash-  │
                     │ nator, colli-│     │ board: grid,     │
                     │ sion checks  │     │ robot, live path │
                     └──────────────┘     └─────────────────┘
```

Each module has a single responsibility: `map.py` never knows about
algorithms, `algorithms.py` never knows about the UI, `scheduler.py` orders
work but doesn't compute paths itself, and `ui_pygame.py` only renders —
it never contains pathfinding logic. This separation is what let the
multi-robot extension (`multi_robot.py`) get added without modifying a
single line of the existing single-robot algorithm code.

---

## The algorithms

| Algorithm | Optimal? | Speed | Used for |
|---|---|---|---|
| **A\*** | Yes | Fast | Baseline optimal search, short/medium hops |
| **Dijkstra** | Yes | Slowest | Exhaustive baseline for comparison |
| **Greedy Best-First** | No | Fastest | Long straight corridors where near-optimal is fine |
| **Hybrid** | Emergency: yes. Normal: ~near-optimal | Fast | Default — priority-aware |

The **Hybrid** algorithm is the project's core design contribution:

- **Emergency deliveries** run pure A* (`f = g + h`) — full optimality guarantee, no compromise.
- **Normal deliveries** run a slightly greedy-biased A* (`f = g + 1.05·h`) — trading a
  small, bounded amount of optimality for meaningfully fewer nodes explored.

### Multi-robot coordination (`multi_robot.py`)

Single-agent A* doesn't know other robots exist. `FleetCoordinator` plans robots
**sequentially**, and each robot's path reserves `(cell, timestep)` pairs in a
shared table. Later robots search over `(row, col, time)` instead of just
`(row, col)`, treating those reservations as temporary obstacles — this is the
standard **Cooperative A\*** approach to multi-agent pathfinding. It also models
robots that finish and idle at their final stop as *permanently* occupying that
cell, and auto-staggers departures when robots share a single depot cell.

**Verified result:** a 4-robot fleet (with one emergency delivery) plans and
executes with **zero vertex collisions and zero edge-swap collisions**,
confirmed by an automated pairwise conflict checker across every timestep.

![Multi-robot fleet, mid-route](assets/multi_robot_fleet.png)
*Four robots routed simultaneously through the hospital — all four paths
share the corridor near the pharmacy without ever colliding.*

---

## Benchmark results

Ran 300 randomized start/goal pairs through all four algorithms on the same
hospital grid (`python benchmark.py --trials 300`):

![Benchmark comparison](assets/benchmark_summary.png)

| Algorithm | Avg. nodes explored | Avg. time (ms) | Avg. path cost |
|---|---|---|---|
| A* | 38.8 | 0.221 | 13.4 |
| Dijkstra | 145.0 | 0.722 | 13.4 |
| Greedy BFS | 14.4 | 0.048 | 16.5 |
| **Hybrid** | **20.9** | **0.126** | **13.4** |

This is the whole thesis of the project in one table: **Hybrid matches A* and
Dijkstra's optimal path cost (13.4) while exploring ~46% fewer nodes than A*
and ~86% fewer than Dijkstra** — the priority-aware greedy bias earns real
speed without giving up correctness on the deliveries that matter most.

Raw per-trial data: `benchmark_results/benchmark_results.csv`.

---

## Live dashboard

![Emergency routing in progress](assets/dashboard_emergency_routing.png)

The dashboard shows, in real time: the delivery queue sorted by priority, the
selected algorithm, live path length / execution time / nodes explored for
the current leg, and a side-by-side comparison of all four algorithms
computed for the *same* start/goal pair — so you can see the trade-off happen
live, not just read about it.

---

## Running it

```bash
pip install -r requirements.txt

# interactive single-robot dashboard
python main.py

# collision-free multi-robot fleet demo (headless-safe, saves PNG frames)
python multi_robot_demo.py

# algorithm benchmark (generates CSV + comparison chart)
python benchmark.py --trials 300

# test suite with coverage
pytest tests/ -v --cov=map --cov=algorithms --cov=scheduler --cov=multi_robot
```

---

## Engineering notes

Writing tests for this project surfaced two real, non-obvious bugs rather
than confirming what I already assumed:

1. **Room-entry gating gap.** `get_neighbors()` only gated interior cells by
   `target_room_id` for cells typed `ROOM_FLOOR` — but patient beds are a
   *different* cell type (`PATIENT`). In rooms where the bed sits directly
   next to the door (Room 1), a robot could reach the bed without ever being
   routed into that room. Fixed by gating both `ROOM_FLOOR` and `PATIENT`
   cells identically. Covered by
   `test_patient_bed_adjacent_to_door_requires_room_id`.

2. **Reservation table only had a 1-step safety buffer.** A robot that
   finished its route and "parked" at its final cell (e.g. back at the
   charging dock) was only protected from collisions for one extra timestep
   — a robot arriving much later could walk straight through it. Fixed by
   modeling finished robots as *permanently* occupying their final cell via
   a dedicated `parked` lookup in `space_time_astar`, rather than trying to
   brute-force reserve thousands of individual timesteps. Covered by
   `test_two_robots_with_identical_final_destination_cannot_both_park_there`.

**Known limitation:** if two robots' routes end at the *exact same single
cell*, the planner correctly reports it can't find a collision-free path for
the second robot (logged as a warning) rather than producing an unsafe one.
A production fleet would resolve this with a queuing/holding-bay policy —
out of scope here, but the failure mode is explicit and tested rather than silent.

---

## Project structure

```
map.py                 Grid, rooms, doors, obstacles, cell costs
algorithms.py           A*, Dijkstra, Greedy BFS, Hybrid, Space-Time A*
scheduler.py            Priority sorting, waypoint sequencing
multi_robot.py          Cooperative multi-robot fleet coordination
ui_pygame.py             Real-time dashboard rendering
main.py                 CLI entry point (single robot)
multi_robot_demo.py      Multi-robot fleet demo / screenshot generator
benchmark.py             Empirical algorithm comparison + chart generation
logging_config.py        Centralized logging setup
config/hospital_layout.json   Data-driven floor plan
tests/                   42 pytest tests, 96% coverage
.github/workflows/ci.yml Automated test + benchmark pipeline
```

## Possible extensions

- Full multi-agent search (Conflict-Based Search) instead of prioritized planning, for provably optimal fleet-wide makespan
- Dynamic replanning with D* Lite for moving obstacles
- A queuing policy for robots sharing a single destination cell
- Web-based (non-Pygame) front end for browser deployment
