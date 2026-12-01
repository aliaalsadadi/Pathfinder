import argparse
import csv
import os
import time
from functools import partial

from astar import astar
from bfs import bfs
from dfs import dfs
from heurstics import euclidean_dist, manhattan_dist  # your module's spelling
from maze import load_maze
from viz import animate, draw


ALGORITHMS = {
    "bfs": bfs,
    "dfs": dfs,
    "astar_manhattan": partial(astar, h=manhattan_dist),
    "astar_euclidean": partial(astar, h=euclidean_dist),
}

# Animations: a GIF of each search (plus an MP4 if ffmpeg is installed), saved
# next to its PNG. Defaults for the --animate / --animate-max-size flags.
ANIMATE = True
ANIMATE_MAX_SIZE = 100  # only animate mazes up to N x N


def timed(algorithm, maze, start, goal):
    t = time.perf_counter()
    result = algorithm(maze, start, goal)
    elapsed_time = time.perf_counter() - t
    return result, elapsed_time


def run_maze(name, rows, animate_max_size=0):
    maze = load_maze(name)
    n, m = len(maze), len(maze[0])
    start, goal = (0, 0), (n - 1, m - 1)

    draw(maze, [], [], start, goal, f"maze raw {name}", f"runs/raw/{name}.png")

    for algo_name, algo in ALGORITHMS.items():
        result, seconds = timed(algo, maze, start, goal)
        path, explored, *extra = result  # extra is [] for BFS/DFS, [f_values] for A*

        rows.append(
            {
                "maze": name,
                "size": f"{n}x{m}",
                "algorithm": algo_name,
                "time_s": seconds,
                "path_length": len(path) if path else None,
                "explored": len(explored),
            }
        )

        if path is None:
            continue

        labels = None
        if extra:
            labels = {cell: f"{value:.4g}" for cell, value in extra[0].items()}

        title = f"{algo_name}, path: {len(path)}, explored: {len(explored)}"
        draw(
            maze,
            path,
            explored,
            start,
            goal,
            title,
            f"runs/{algo_name}/{name}.png",
            labels=labels,
        )

        # Rendered after timed() returns, so it never counts towards time_s.
        if max(n, m) <= animate_max_size:
            animate(
                maze, path, explored, start, goal, title, f"runs/{algo_name}/{name}.gif"
            )


def parse_args():
    parser = argparse.ArgumentParser(
        description="Solve every maze in mazes/ with every algorithm."
    )
    parser.add_argument(
        "--animate",
        action=argparse.BooleanOptionalAction,
        default=ANIMATE,
        help="save a GIF of each search next to its PNG (default: %(default)s)",
    )
    parser.add_argument(
        "--animate-max-size",
        type=int,
        default=ANIMATE_MAX_SIZE,
        metavar="N",
        help="only animate mazes up to N x N (default: %(default)s)",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    animate_max_size = args.animate_max_size if args.animate else 0

    for folder in ["raw", *ALGORITHMS]:
        os.makedirs(f"runs/{folder}", exist_ok=True)

    rows = []
    for file_name in sorted(os.listdir("mazes")):
        if file_name.endswith(".txt"):
            run_maze(os.path.splitext(file_name)[0], rows, animate_max_size)

    with open("runs/results.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
