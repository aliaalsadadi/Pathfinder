import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

# 0 free, 1 wall, 2 explored, 3 path, 4 start, 5 goal
COLORS = ["white", "black", "#bcd7f5", "#e8a33d", "green", "red"]


def to_grid(maze, path, explored, start, goal):
    grid = [[0 if cell == " " else 1 for cell in row] for row in maze]

    for i, j in explored:
        grid[i][j] = 2
    for i, j in path:
        grid[i][j] = 3
    grid[start[0]][start[1]] = 4
    grid[goal[0]][goal[1]] = 5
    return grid


def draw(maze, path, explored, start, goal, title, out_file, labels=None):
    grid = to_grid(maze, path, explored, start, goal)

    dpi = 150
    cells = max(len(maze), len(maze[0]))
    side = max(6, 4 * cells / dpi)  # inches, about 4 pixels per cell
    plt.figure(figsize=(side, side))

    plt.imshow(
        grid, cmap=ListedColormap(COLORS), vmin=0, vmax=5, interpolation="nearest"
    )
    # Only draw per-cell f-value labels on small mazes. On large grids the
    # thousands of overlapping numbers merge into a solid black blob that hides
    # the path and explored cells, so we skip them.
    if labels and cells <= 25:
        for (r, c), text in labels.items():
            plt.text(c, r, text, ha="center", va="center", fontsize=7)
    plt.title(title)
    plt.xticks([])
    plt.yticks([])
    plt.savefig(out_file, dpi=dpi, bbox_inches="tight")
    plt.close()
