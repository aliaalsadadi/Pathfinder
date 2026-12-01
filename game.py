"""Pathfinder game: build a maze, choose an algorithm and watch it search.

Run with `python game.py`. The model below (Board, Replay, Session) has no
drawing code, so the search and replay logic can be tested without a window.
"""

from __future__ import annotations

import os
import random
import re
from dataclasses import dataclass

import numpy as np

from main import ALGORITHMS, timed
from maze import generate_solvable_maze, load_maze

GRID_SIZES = [5, 10, 15, 20, 30, 40, 50, 75, 100]
DEFAULT_SIZE = 20
RANDOM_DENSITY = 0.3  # share of wall cells in a random maze, as in maze.py
MAZE_DIR = "mazes"

SPEEDS = [10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 25000, 100000]
DEFAULT_SPEED = 250  # cells per second

# Cell codes, in the same order as viz.COLORS.
FREE, WALL, EXPLORED, PATH, START, GOAL = range(6)

WALL_TOOL, ERASE_TOOL, START_TOOL, GOAL_TOOL = "Wall", "Erase", "Start", "Goal"
TOOLS = [WALL_TOOL, ERASE_TOOL, START_TOOL, GOAL_TOOL]


class Board:
    """The maze being built: a wall mask plus the start and goal cells.
    Start and goal are never walls."""

    def __init__(self, walls):
        self.walls = walls
        rows, cols = walls.shape
        self.start = (0, 0)  # same corners as main.py
        self.goal = (rows - 1, cols - 1)
        self.walls[self.start] = self.walls[self.goal] = False

    @classmethod
    def empty(cls, rows, cols):
        return cls(np.zeros((rows, cols), dtype=bool))

    @classmethod
    def from_maze(cls, maze):
        """Build from the list-of-rows format of maze.py (" " free, "#" wall)."""
        return cls(np.array([[cell != " " for cell in row] for row in maze]))

    @property
    def shape(self):
        return self.walls.shape

    def to_maze(self):
        """The list-of-rows format that the search functions take."""
        return [["#" if wall else " " for wall in row] for row in self.walls.tolist()]

    def set_wall(self, cell, wall):
        if cell not in (self.start, self.goal):
            self.walls[cell] = wall

    def move_start(self, cell):
        if cell != self.goal:
            self.walls[cell] = False
            self.start = cell

    def move_goal(self, cell):
        if cell != self.start:
            self.walls[cell] = False
            self.goal = cell

    def codes(self):
        """Cell codes (FREE, WALL, START, GOAL) of the bare maze."""
        codes = self.walls.astype(np.uint8)
        codes[self.start] = START
        codes[self.goal] = GOAL
        return codes


@dataclass
class SearchResult:
    path: list | None
    explored: list  # cells in the order they were visited
    time_ms: float


def run_search(board, algorithm):
    """Run one of main.ALGORITHMS on the board, timed the same way as main.py."""
    (path, explored, *_), seconds = timed(
        algorithm, board.to_maze(), board.start, board.goal
    )
    return SearchResult(path, explored, seconds * 1000)


class Replay:
    """Plays back a finished search: the explored cells turn blue in visit
    order, then the path is drawn from start to goal."""

    def __init__(self, result, board):
        self.result = result
        self.path = result.path or []
        self.codes = board.codes()
        self.keep = {board.start, board.goal}  # these keep their own colours
        self.explored_shown = 0
        self.path_shown = 0
        self.paused = False
        self._budget = 0.0  # fraction of a cell carried over between updates

    @property
    def done(self):
        return (
            self.explored_shown == len(self.result.explored)
            and self.path_shown == len(self.path)
        )

    @property
    def status(self):
        if not self.done:
            return "Paused" if self.paused else "Searching"
        return "Path found" if self.result.path is not None else "No path found"

    def advance(self, count):
        """Reveal up to `count` more cells; returns how many were revealed."""
        revealed = 0
        while revealed < count and not self.done:
            if self.explored_shown < len(self.result.explored):
                cell, code = self.result.explored[self.explored_shown], EXPLORED
                self.explored_shown += 1
            else:
                cell, code = self.path[self.path_shown], PATH
                self.path_shown += 1
            if cell not in self.keep:
                self.codes[cell] = code
            revealed += 1
        return revealed

    def update(self, dt, speed):
        """Reveal `speed` cells per second for `dt` seconds unless paused."""
        if self.paused or self.done:
            return 0
        self._budget += dt * speed
        count = int(self._budget)
        self._budget -= count
        return self.advance(count)


def next_size(current, step):
    """The grid size after pressing - (step -1) or + (step 1)."""
    if step > 0:
        return next((s for s in GRID_SIZES if s > current), GRID_SIZES[-1])
    return next((s for s in reversed(GRID_SIZES) if s < current), GRID_SIZES[0])


def list_maze_files():
    """Maze names in mazes/ (without .txt), in natural order: 10 before 100."""
    names = [os.path.splitext(f)[0] for f in os.listdir(MAZE_DIR) if f.endswith(".txt")]
    return sorted(names, key=lambda name: [
        int(part) if part.isdigit() else part for part in re.split(r"(\d+)", name)
    ])


def line_cells(a, b):
    """Cells on the straight line from a to b (Bresenham), so a fast mouse drag
    doesn't skip cells."""
    (r0, c0), (r1, c1) = a, b
    dc, dr = abs(c1 - c0), -abs(r1 - r0)
    step_c, step_r = (1 if c0 < c1 else -1), (1 if r0 < r1 else -1)
    error = dc + dr
    cells = [(r0, c0)]
    while (r0, c0) != (r1, c1):
        double = 2 * error
        if double >= dr:
            error += dr
            c0 += step_c
        if double <= dc:
            error += dc
            r0 += step_r
        cells.append((r0, c0))
    return cells


class Session:
    """The game state and every action a player can take. Editing is locked
    while a search is in progress; editing after it finishes clears the results."""

    def __init__(self, rng=None):
        self.board = Board.empty(DEFAULT_SIZE, DEFAULT_SIZE)
        self.tool = WALL_TOOL
        self.algorithm = next(iter(ALGORITHMS))
        self.speed = DEFAULT_SPEED
        self.maze_files = list_maze_files()
        self.maze_index = 0
        self.replay = None
        self.search_queued = False
        self.rng = rng or random.Random()

    @property
    def editable(self):
        return not self.search_queued and (self.replay is None or self.replay.done)

    @property
    def searching(self):
        return not self.editable

    @property
    def status(self):
        if self.search_queued:
            return "Searching"
        return self.replay.status if self.replay else "Ready"

    @property
    def maze_file(self):
        return self.maze_files[self.maze_index] if self.maze_files else None

    def codes(self):
        """What the grid shows right now, as cell codes."""
        return self.replay.codes if self.replay else self.board.codes()

    def _begin_edit(self):
        """Allow a change only when no search is in progress, and clear old results."""
        if not self.editable:
            return False
        self.replay = None
        return True

    # 1. Grid size
    def change_size(self, step):
        size = next_size(self.board.shape[0], step)
        if (size, size) != self.board.shape and self._begin_edit():
            self.board = Board.empty(size, size)

    # 2. Build the maze
    def select_tool(self, tool):
        self.tool = tool

    def paint(self, cells, tool):
        """Apply a tool to cells: walls are drawn or erased on all of them,
        start or goal moves to the last one."""
        if not cells or not self._begin_edit():
            return
        if tool == START_TOOL:
            self.board.move_start(cells[-1])
        elif tool == GOAL_TOOL:
            self.board.move_goal(cells[-1])
        else:
            for cell in cells:
                self.board.set_wall(cell, tool == WALL_TOOL)

    def clear_walls(self):
        if self._begin_edit():
            self.board.walls[:] = False

    def randomize(self):
        if self._begin_edit():
            rows, cols = self.board.shape
            seed = self.rng.randrange(1_000_000)
            maze = generate_solvable_maze(rows, cols, RANDOM_DENSITY, seed)
            self.board = Board.from_maze(maze)

    def pick_maze_file(self, step):
        if self.maze_files:
            self.maze_index = (self.maze_index + step) % len(self.maze_files)

    def load_maze_file(self):
        if self.maze_file and self._begin_edit():
            self.board = Board.from_maze(load_maze(self.maze_file))

    # 3. Algorithm
    def select_algorithm(self, name):
        if self._begin_edit():
            self.algorithm = name

    # 4. Start
    def start(self):
        """Queue a search; update() runs it. The App updates before handling
        input, so 'Searching' is drawn before a slow search blocks the window."""
        if self.editable:
            self.replay = None
            self.search_queued = True

    def toggle_pause(self):
        if self.replay and not self.replay.done:
            self.replay.paused = not self.replay.paused

    def start_or_pause(self):
        if self.editable:
            self.start()
        else:
            self.toggle_pause()

    def reset(self):
        """Clear the search results and keep the maze."""
        self.replay = None
        self.search_queued = False

    def change_speed(self, step):
        index = SPEEDS.index(self.speed) + step
        self.speed = SPEEDS[max(0, min(index, len(SPEEDS) - 1))]

    def update(self, dt):
        """Run a queued search or advance the replay; True if the grid changed."""
        if self.search_queued:
            self.search_queued = False
            result = run_search(self.board, ALGORITHMS[self.algorithm])
            self.replay = Replay(result, self.board)
            return True
        return bool(self.replay and self.replay.update(dt, self.speed))
