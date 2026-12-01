"""Generate the performance comparison charts used in the report.

Reads runs/results.csv, averages each metric over the five mazes of every size,
and writes three line charts (nodes explored, execution time, path length) into
report/charts/.
"""
import csv
import os
import statistics
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(PROJ, "report", "charts")

ALGOS = ["bfs", "dfs", "astar_manhattan", "astar_euclidean"]
LABELS = {"bfs": "BFS", "dfs": "DFS",
          "astar_manhattan": "A* (Manhattan)", "astar_euclidean": "A* (Euclidean)"}
# Academic, blue-free palette (black + earthy tones)
COLORS = {"bfs": "#000000", "dfs": "#b2182b",
          "astar_manhattan": "#1a7a3a", "astar_euclidean": "#7a4ea8"}


def load():
    agg = defaultdict(lambda: defaultdict(list))
    with open(os.path.join(PROJ, "runs", "results.csv")) as f:
        for r in csv.DictReader(f):
            if r["maze"].startswith("test"):
                continue
            size = int(r["size"].split("x")[0])
            agg[size][r["algorithm"]].append({
                "time": float(r["time_s"]),
                "path": int(r["path_length"]) if r["path_length"] else None,
                "explored": int(r["explored"]),
            })
    return agg


def mean(agg, size, algo, key):
    vals = [d[key] for d in agg[size][algo] if d[key] is not None]
    return statistics.mean(vals) if vals else float("nan")


def line_chart(agg, sizes, key, ylabel, fname, logy=False):
    plt.figure(figsize=(7, 4.2))
    for algo in ALGOS:
        ys = [mean(agg, s, algo, key) for s in sizes]
        plt.plot(sizes, ys, marker="o", linewidth=2,
                 label=LABELS[algo], color=COLORS[algo])
    plt.xlabel("Maze size (N for an N x N grid)")
    plt.ylabel(ylabel)
    if logy:
        plt.yscale("log")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, fname), dpi=150)
    plt.close()
    print("wrote", fname)


def main():
    os.makedirs(OUT, exist_ok=True)
    agg = load()
    sizes = sorted(agg)
    line_chart(agg, sizes, "explored", "Nodes explored (mean of 5 mazes)",
               "chart_explored.png")
    line_chart(agg, sizes, "time", "Execution time in seconds (log scale)",
               "chart_time.png", logy=True)
    line_chart(agg, sizes, "path", "Path length (cells, mean of 5)",
               "chart_path.png")


if __name__ == "__main__":
    main()
