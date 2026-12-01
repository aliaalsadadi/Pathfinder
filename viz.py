import math
import os

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FFMpegWriter, FuncAnimation, PillowWriter
from matplotlib.colors import ListedColormap

# 0 free, 1 wall, 2 explored, 3 path, 4 start, 5 goal
COLORS = ["white", "black", "#bcd7f5", "#e8a33d", "green", "red"]

# Animation frame budget: big mazes reveal several cells per frame so every
# animation stays at roughly 150-300 frames, whatever the maze size.
EXPLORE_FRAMES = 200  # at most this many frames for the exploration phase
PATH_FRAMES = 60  # at most this many frames for drawing the path
HOLD_FRAMES = 25  # repeat the finished picture for 1 s before the GIF loops
FPS = 25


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


def _batch_ends(total, max_frames):
    """How many cells are shown after each frame when revealing `total` cells
    in at most `max_frames` frames, e.g. (10, 4) -> [3, 6, 9, 10]."""
    if total == 0:
        return []
    step = math.ceil(total / max_frames)
    return list(range(step, total, step)) + [total]


def animate(maze, path, explored_in_order, start, goal, title, out_file, dpi=100):
    """Save a GIF of the search: explored cells turn blue in the order they were
    visited, then the path is drawn in orange from start to goal. The last frame
    shows the same cells as draw(). An MP4 is saved as well if ffmpeg is installed."""
    base = np.array(to_grid(maze, [], [], start, goal))
    explored = np.array(explored_in_order, dtype=int).reshape(-1, 2)
    path_cells = np.array(path or [], dtype=int).reshape(-1, 2)

    # A frame is (explored cells shown, path cells shown); frame 0 is the bare maze.
    frames = [(0, 0)]
    frames += [(k, 0) for k in _batch_ends(len(explored), EXPLORE_FRAMES)]
    frames += [(len(explored), j) for j in _batch_ends(len(path_cells), PATH_FRAMES)]
    frames += [frames[-1]] * HOLD_FRAMES

    def grid_at(frame):
        k, j = frame
        grid = base.copy()
        grid[explored[:k, 0], explored[:k, 1]] = 2
        grid[path_cells[:j, 0], path_cells[:j, 1]] = 3
        grid[start] = 4  # start and goal keep their colours the whole time
        grid[goal] = 5
        return grid

    cells = max(len(maze), len(maze[0]))
    side = max(6, 2 * cells / dpi)  # inches, at least 2 pixels per cell
    fig, ax = plt.subplots(figsize=(side, side), dpi=dpi)
    image = ax.imshow(
        grid_at(frames[0]),
        cmap=ListedColormap(COLORS),
        vmin=0,
        vmax=5,
        interpolation="nearest",
    )
    ax.set_title(title)
    ax.set_xticks([])
    ax.set_yticks([])
    fig.tight_layout()

    def update(frame):
        image.set_data(grid_at(frame))
        return [image]

    anim = FuncAnimation(fig, update, frames=frames, cache_frame_data=False)
    # dpi is passed explicitly: on HiDPI screens fig.dpi can be doubled by the backend.
    anim.save(out_file, writer=PillowWriter(fps=FPS), dpi=dpi)
    if FFMpegWriter.isAvailable():
        mp4_file = os.path.splitext(out_file)[0] + ".mp4"
        anim.save(mp4_file, writer=FFMpegWriter(fps=FPS), dpi=dpi)
    plt.close(fig)
