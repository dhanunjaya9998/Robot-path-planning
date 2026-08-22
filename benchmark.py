"""
benchmark.py – Empirical comparison of A*, Dijkstra, Greedy BFS, and Hybrid.

Runs every algorithm on the same large set of randomized start/goal pairs
across the hospital grid, records path length / execution time / nodes
explored, and produces:
  - benchmark_results.csv   (raw per-trial data)
  - benchmark_summary.png   (bar charts: avg nodes explored, avg time, path optimality)

Usage:
    python benchmark.py [--trials 300] [--seed 42] [--outdir results]
"""
from __future__ import annotations

import argparse
import csv
import logging
import random
import statistics as stats
from pathlib import Path

from map import GridMap
from algorithms import astar, dijkstra, greedy_bfs, hybrid

logging.basicConfig(level=logging.WARNING)

ALGORITHMS = {
    "A*": astar,
    "Dijkstra": dijkstra,
    "Greedy BFS": greedy_bfs,
    "Hybrid": hybrid,
}


def random_corridor_cell(gm, rng):
    """Pick a random walkable corridor cell (not inside a room)."""
    while True:
        r = rng.randrange(0, 20)
        c = rng.randrange(0, 20)
        if gm.is_corridor(r, c) or (r, c) in (
            gm.charging_pos, gm.pharmacy_pos, gm.reception_pos, gm.billing_pos
        ):
            return (r, c)


def run_benchmark(trials: int, seed: int):
    rng = random.Random(seed)
    gm = GridMap()
    rows = []

    for trial in range(trials):
        start = random_corridor_cell(gm, rng)
        goal = random_corridor_cell(gm, rng)
        if start == goal:
            continue
        for name, fn in ALGORITHMS.items():
            path, dist, ms, nodes, _ = fn(gm, start, goal)
            rows.append({
                "trial": trial,
                "algorithm": name,
                "start": start,
                "goal": goal,
                "path_len": len(path) - 1 if path else -1,
                "cost": dist,
                "time_ms": ms,
                "nodes_explored": nodes,
                "reached": bool(path),
            })
    return rows


def write_csv(rows, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def summarize(rows):
    by_algo = {name: [] for name in ALGORITHMS}
    for r in rows:
        if r["reached"]:
            by_algo[r["algorithm"]].append(r)

    summary = {}
    for name, trials in by_algo.items():
        if not trials:
            continue
        summary[name] = {
            "avg_time_ms": stats.mean(t["time_ms"] for t in trials),
            "avg_nodes": stats.mean(t["nodes_explored"] for t in trials),
            "avg_cost": stats.mean(t["cost"] for t in trials),
            "success_rate": len(trials) / (len(rows) / len(ALGORITHMS)),
        }
    return summary


def plot_summary(summary, out_path: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    names = list(summary.keys())
    colors = {"A*": "#2378dc", "Dijkstra": "#e0620a", "Greedy BFS": "#1caf5f", "Hybrid": "#9b30d9"}
    bar_colors = [colors.get(n, "#888888") for n in names]

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    fig.suptitle("Pathfinding Algorithm Comparison — Hospital Robot Delivery",
                 fontsize=13, fontweight="bold")

    # 1. Avg nodes explored (efficiency)
    ax = axes[0]
    vals = [summary[n]["avg_nodes"] for n in names]
    ax.bar(names, vals, color=bar_colors)
    ax.set_title("Avg. Nodes Explored\n(lower = more efficient search)")
    ax.set_ylabel("Nodes explored")
    for i, v in enumerate(vals):
        ax.text(i, v, f"{v:.1f}", ha="center", va="bottom", fontsize=9)

    # 2. Avg execution time
    ax = axes[1]
    vals = [summary[n]["avg_time_ms"] for n in names]
    ax.bar(names, vals, color=bar_colors)
    ax.set_title("Avg. Execution Time\n(lower = faster)")
    ax.set_ylabel("Time (ms)")
    for i, v in enumerate(vals):
        ax.text(i, v, f"{v:.3f}", ha="center", va="bottom", fontsize=9)

    # 3. Avg path cost (optimality — lower is better, A*/Dijkstra are optimal)
    ax = axes[2]
    vals = [summary[n]["avg_cost"] for n in names]
    ax.bar(names, vals, color=bar_colors)
    ax.set_title("Avg. Path Cost\n(lower = shorter/cheaper route)")
    ax.set_ylabel("Path cost")
    for i, v in enumerate(vals):
        ax.text(i, v, f"{v:.1f}", ha="center", va="bottom", fontsize=9)

    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(axis="x", rotation=15)

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, dpi=150)
    print(f"Saved chart to {out_path}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--trials", type=int, default=300)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--outdir", type=str, default="benchmark_results")
    args = ap.parse_args()

    outdir = Path(args.outdir)
    print(f"Running {args.trials} randomized trials per algorithm...")
    rows = run_benchmark(args.trials, args.seed)
    write_csv(rows, outdir / "benchmark_results.csv")
    print(f"Saved raw results to {outdir / 'benchmark_results.csv'}")

    summary = summarize(rows)
    print("\n=== Summary (successful trials only) ===")
    print(f"{'Algorithm':<12}{'AvgTime(ms)':>14}{'AvgNodes':>12}{'AvgCost':>10}{'SuccessRate':>13}")
    for name, s in summary.items():
        print(f"{name:<12}{s['avg_time_ms']:>14.4f}{s['avg_nodes']:>12.1f}"
              f"{s['avg_cost']:>10.1f}{s['success_rate']*100:>12.1f}%")

    plot_summary(summary, outdir / "benchmark_summary.png")


if __name__ == "__main__":
    main()
