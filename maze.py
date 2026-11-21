import random

from bfs import bfs


def save_maze(maze, file_name):
    with open(f"mazes/{file_name}.txt", "w") as file:
        rows = []
        for row in maze:
            rows.append(",".join(row))
        file.write("\n".join(rows))


def load_maze(file_name):
    maze = []
    with open(f"mazes/{file_name}.txt", "r") as file:
        for line in file:
            line = line.strip("\n")
            row = line.split(",")
            maze.append(row)

    return maze


def generate_maze(n, m, density=0.4, seed=0):
    rng = random.Random(seed)
    maze = [
        ["#" if rng.random() < density else " " for _ in range(m)] for _ in range(n)
    ]
    return maze


def generate_solvable_maze(n, m, density=0.3, seed=0):
    while True:
        maze = generate_maze(n, m, density, seed)
        path, _ = bfs(maze, (0, 0), (n - 1, m - 1))
        if path is not None:
            return maze
        seed += 1  # try the next seed


if __name__ == "__main__":
    for size in (10, 20, 50, 100, 200, 500):
        for i in range(5):
            maze = generate_solvable_maze(size, size, 0.3, seed=i * 1000)
            save_maze(maze, f"maze_{size}_d30_{i}")
