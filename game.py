"""Pathfinder game: build a maze, choose an algorithm and watch it search.

Run with `python game.py`. The window has the grid on the left and a control
panel on the right, numbered like the four steps: 1. grid size, 2. build the
maze, 3. algorithm, 4. start the step-by-step simulation.

The model (Board, Replay, Session) has no drawing code, so the search and
replay logic can be tested without a window; App does input and drawing.
"""

from __future__ import annotations

import asyncio
import os
import random
import re
import time
from dataclasses import dataclass
from functools import partial

import numpy as np
import pygame

from astar import astar
from bfs import bfs
from dfs import dfs
from heurstics import euclidean_dist, manhattan_dist
from maze import generate_solvable_maze, load_maze


# Algorithm registry and timer, inlined from main.py so the game carries no
# matplotlib dependency and can be compiled to WebAssembly with pygbag.
ALGORITHMS = {
    "bfs": bfs,
    "dfs": dfs,
    "astar_manhattan": partial(astar, h=manhattan_dist),
    "astar_euclidean": partial(astar, h=euclidean_dist),
}


def timed(algorithm, maze, start, goal):
    t = time.perf_counter()
    result = algorithm(maze, start, goal)
    return result, time.perf_counter() - t

GRID_SIZES = [5, 10, 15, 20, 30, 40, 50, 75, 100]
DEFAULT_SIZE = 20
RANDOM_DENSITY = 0.3  # share of wall cells in a random maze, as in maze.py
MAZE_DIR = "mazes"

SPEEDS = [10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 25000, 100000]
DEFAULT_SPEED = 250  # cells per second

# Cell codes, in the same order as viz.COLORS.
FREE, WALL, EXPLORED, PATH, START, GOAL = range(6)

CELL_NAMES = ["Free", "Wall", "Explored", "Path", "Start", "Goal"]
# viz.COLORS converted to RGB once, hardcoded here so the cells match the PNGs
# exactly (matplotlib's "green" is #008000, not pygame's) without importing
# matplotlib: white, black, #bcd7f5, #e8a33d, green, red.
CELL_RGB = np.array(
    [[255, 255, 255], [0, 0, 0], [188, 215, 245],
     [232, 163, 61], [0, 128, 0], [255, 0, 0]], np.uint8)

WALL_TOOL, ERASE_TOOL, START_TOOL, GOAL_TOOL = "Wall", "Erase", "Start", "Goal"
TOOLS = [WALL_TOOL, ERASE_TOOL, START_TOOL, GOAL_TOOL]
ALGORITHM_LABELS = {
    "bfs": "BFS",
    "dfs": "DFS",
    "astar_manhattan": "A* Manhattan",
    "astar_euclidean": "A* Euclidean",
}

# Window layout (pixels)
WINDOW_SIZE = (1120, 760)
GRID_AREA = pygame.Rect(20, 20, 720, 720)
PANEL = pygame.Rect(770, 20, 330, 720)
BUTTON_HEIGHT = 30
GAP = 8
CRISP_MIN_CELL = 4  # cells at least this big get a whole number of pixels
GRID_LINE_MIN_CELL = 12  # smaller cells are drawn without grid lines
FPS = 60
MAX_FRAME_TIME = 0.1  # seconds; a slow frame doesn't make the replay jump ahead

# Interface colours (the cells use CELL_RGB)
BACKGROUND = (236, 239, 243)
TEXT = (33, 37, 41)
MUTED = (120, 127, 135)
BUTTON = (255, 255, 255)
BUTTON_SELECTED = (52, 101, 164)
BUTTON_DISABLED = (226, 229, 233)
SELECTED_TEXT = (255, 255, 255)
BORDER = (173, 181, 189)
GRID_LINE = (206, 212, 218)

HELP = [
    "Left-drag: use tool    Right-drag: erase",
    "Space: start/pause    R: reset    Esc: quit",
]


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
        codes = np.where(self.walls, WALL, FREE).astype(np.uint8)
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
        """Reveal up to `count` more cells."""
        for _ in range(count):
            if self.done:
                return
            if self.explored_shown < len(self.result.explored):
                cell, code = self.result.explored[self.explored_shown], EXPLORED
                self.explored_shown += 1
            else:
                cell, code = self.path[self.path_shown], PATH
                self.path_shown += 1
            if cell not in self.keep:
                self.codes[cell] = code

    def update(self, dt, speed):
        """Reveal `speed` cells per second for `dt` seconds unless paused."""
        if self.paused or self.done:
            return
        self._budget += dt * speed
        count = int(self._budget)
        self._budget -= count
        self.advance(count)


def next_size(current, step):
    """The grid size after pressing - (step -1) or + (step 1)."""
    if step > 0:
        return next((s for s in GRID_SIZES if s > current), GRID_SIZES[-1])
    return next((s for s in reversed(GRID_SIZES) if s < current), GRID_SIZES[0])


def list_maze_files():
    """Maze names in mazes/ (without .txt), in natural order: 10 before 100.
    Returns [] when there is no mazes/ folder (e.g. in the web build)."""
    try:
        files = os.listdir(MAZE_DIR)
    except FileNotFoundError:
        return []
    names = [os.path.splitext(f)[0] for f in files if f.endswith(".txt")]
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
        """Run a queued search, or advance the replay by dt seconds."""
        if self.search_queued:
            self.search_queued = False
            result = run_search(self.board, ALGORITHMS[self.algorithm])
            self.replay = Replay(result, self.board)
        elif self.replay:
            self.replay.update(dt, self.speed)


def grid_geometry(shape):
    """Screen rect of a grid with this (rows, cols) shape, and its cell size in
    pixels: as large as fits in GRID_AREA, centred."""
    rows, cols = shape
    cell = min(GRID_AREA.w / cols, GRID_AREA.h / rows)
    if cell >= CRISP_MIN_CELL:
        cell = int(cell)
    rect = pygame.Rect(0, 0, round(cols * cell), round(rows * cell))
    rect.center = GRID_AREA.center
    return rect, cell


def render_cells(codes, size):
    """Colour the cell codes with numpy (one pixel per cell) and scale the
    result to `size`, instead of drawing one rect per cell."""
    pixels = CELL_RGB[codes].swapaxes(0, 1)  # surfarray indexes (x, y)
    return pygame.transform.scale(pygame.surfarray.make_surface(pixels), size)


def draw_grid_lines(surface, rect, shape):
    rows, cols = shape
    for c in range(1, cols):
        x = rect.x + c * rect.w // cols
        pygame.draw.line(surface, GRID_LINE, (x, rect.top), (x, rect.bottom - 1))
    for r in range(1, rows):
        y = rect.y + r * rect.h // rows
        pygame.draw.line(surface, GRID_LINE, (rect.left, y), (rect.right - 1, y))


class Button:
    """A panel button. label, enabled and selected may be functions, so the
    button always shows the current state of the session."""

    def __init__(self, rect, label, action, enabled=True, selected=False):
        self.rect = rect
        self.label = label
        self.action = action
        self.enabled = enabled
        self.selected = selected

    @staticmethod
    def _value(attribute):
        return attribute() if callable(attribute) else attribute

    def text(self):
        return self._value(self.label)

    def is_enabled(self):
        return self._value(self.enabled)

    def is_selected(self):
        return self._value(self.selected)


class App:
    """The window: the grid on the left and the numbered control panel on the
    right. Turns mouse and keys into Session calls and draws the session."""

    def __init__(self, session=None):
        pygame.init()
        self.screen = pygame.display.set_mode(WINDOW_SIZE)
        pygame.display.set_caption("Pathfinder")
        self.fonts = {
            "title": pygame.font.Font(None, 38),
            "heading": pygame.font.Font(None, 26),
            "body": pygame.font.Font(None, 22),
        }
        self.session = session or Session()
        self.buttons = []
        self.texts = []  # (text or function, font, position, centred, colour)
        self.legend_y = self._build_panel()
        self.drag_tool = None  # tool of the mouse drag in progress
        self.drag_cell = None  # last cell that drag painted
        self._grid_cache = None  # (codes, surface) of the last rendered grid
        self.running = True

    # Panel layout
    def _build_panel(self):
        """Create the buttons and texts of the four steps; returns the y of the legend."""
        s = self.session

        def editable():
            return s.editable

        self._text("Pathfinder", "title", (PANEL.x, PANEL.y))
        y = PANEL.y + 34

        y = self._heading("1. Grid size", y)
        y = self._stepper(y, lambda: "%d x %d" % s.board.shape, s.change_size, editable)

        y = self._heading("2. Build the maze", y)
        y = self._row(y, [
            dict(label=tool, action=partial(s.select_tool, tool),
                 selected=lambda tool=tool: s.tool == tool)
            for tool in TOOLS
        ], editable)
        y = self._row(y, [
            dict(label="Clear", action=s.clear_walls),
            dict(label="Random", action=s.randomize),
        ], editable)
        load_width = 80
        self._stepper(y, lambda: s.maze_file or "no mazes", s.pick_maze_file,
                      editable, width=PANEL.w - load_width - GAP, signs="<>")
        load = pygame.Rect(PANEL.right - load_width, y, load_width, BUTTON_HEIGHT)
        self.buttons.append(Button(load, "Load", s.load_maze_file, editable))
        y += BUTTON_HEIGHT + GAP

        y = self._heading("3. Algorithm", y)
        names = list(ALGORITHMS)
        for pair in (names[:2], names[2:]):
            y = self._row(y, [
                dict(label=ALGORITHM_LABELS[name],
                     action=partial(s.select_algorithm, name),
                     selected=lambda name=name: s.algorithm == name)
                for name in pair
            ], editable)

        y = self._heading("4. Start", y)
        y = self._row(y, [
            dict(label="Start", action=s.start, enabled=editable),
            dict(label=lambda: "Resume" if s.replay and s.replay.paused else "Pause",
                 action=s.toggle_pause, enabled=lambda: s.searching),
            dict(label="Reset", action=s.reset),
        ])
        y = self._stepper(y, lambda: f"Speed: {s.speed:,} cells/s", s.change_speed)

        y += GAP
        self._text(lambda: f"Status: {s.status}", "heading", (PANEL.x, y))
        y += 28
        for name in ("Explored", "Path length", "Algorithm time"):
            self._text(partial(self._stat, name), "body", (PANEL.x, y))
            y += 24

        for i, line in enumerate(HELP):
            self._text(line, "body", (PANEL.x, PANEL.bottom - 20 * (len(HELP) - i)), color=MUTED)
        return y + GAP

    def _text(self, text, font, pos, centred=False, color=TEXT):
        self.texts.append((text, font, pos, centred, color))

    def _heading(self, text, y):
        self._text(text, "heading", (PANEL.x, y + 10))
        return y + 34

    def _row(self, y, specs, enabled=True):
        """Equal-width buttons across the panel. specs are Button keyword
        arguments without the rect. Returns the y below the row."""
        width = (PANEL.w - GAP * (len(specs) - 1)) // len(specs)
        for i, spec in enumerate(specs):
            rect = pygame.Rect(PANEL.x + i * (width + GAP), y, width, BUTTON_HEIGHT)
            self.buttons.append(Button(rect, **{"enabled": enabled, **spec}))
        return y + BUTTON_HEIGHT + GAP

    def _stepper(self, y, value, on_step, enabled=True, width=PANEL.w, signs="-+"):
        """A value between a decrease and an increase button."""
        side = BUTTON_HEIGHT + 6
        minus = pygame.Rect(PANEL.x, y, side, BUTTON_HEIGHT)
        plus = pygame.Rect(PANEL.x + width - side, y, side, BUTTON_HEIGHT)
        self.buttons.append(Button(minus, signs[0], partial(on_step, -1), enabled))
        self.buttons.append(Button(plus, signs[1], partial(on_step, 1), enabled))
        self._text(value, "body", ((minus.right + plus.left) // 2, minus.centery), True)
        return y + BUTTON_HEIGHT + GAP

    def _stat(self, name):
        """One result line: the explored count or path length shown so far,
        or the algorithm time."""
        replay = self.session.replay
        if replay is None:
            value = "-"
        elif name == "Explored":
            value = f"{replay.explored_shown:,}"
        elif name == "Path length":
            value = f"{replay.path_shown:,}" if replay.path_shown else "-"
        else:
            value = f"{replay.result.time_ms:.2f} ms"
        return f"{name}: {value}"

    # Input
    def cell_at(self, pos):
        """The grid cell under a screen position, or None."""
        shape = self.session.board.shape
        rect, _ = grid_geometry(shape)
        if not rect.collidepoint(pos):
            return None
        rows, cols = shape
        return (pos[1] - rect.y) * rows // rect.h, (pos[0] - rect.x) * cols // rect.w

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN:
            self._on_key(event.key)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            self._on_mouse_down(event.pos, event.button)
        elif event.type == pygame.MOUSEMOTION and self.drag_tool:
            self._drag_to(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP:
            self.drag_tool = None

    def _on_key(self, key):
        if key == pygame.K_ESCAPE:
            self.running = False
        elif key == pygame.K_SPACE:
            self.session.start_or_pause()
        elif key == pygame.K_r:
            self.session.reset()

    def _on_mouse_down(self, pos, button):
        if button == 1:
            for b in self.buttons:
                if b.rect.collidepoint(pos):
                    if b.is_enabled():
                        b.action()
                    return
        if button in (1, 3) and self.cell_at(pos) is not None:
            self.drag_tool = self.session.tool if button == 1 else ERASE_TOOL
            self.drag_cell = None
            self._drag_to(pos)

    def _drag_to(self, pos):
        """Paint every cell from the last dragged cell to the one under the mouse."""
        cell = self.cell_at(pos)
        if cell is None:
            self.drag_cell = None  # left the grid: start afresh when it comes back
            return
        cells = line_cells(self.drag_cell, cell) if self.drag_cell else [cell]
        self.session.paint(cells, self.drag_tool)
        self.drag_cell = cell

    # Drawing
    def draw(self):
        self.screen.fill(BACKGROUND)
        self._draw_grid()
        for button in self.buttons:
            self._draw_button(button)
        for text, font, pos, centred, color in self.texts:
            self._blit_text(text() if callable(text) else text, font, pos, centred, color)
        self._draw_legend()

    def _draw_grid(self):
        codes = self.session.codes()
        rect, cell = grid_geometry(codes.shape)
        if self._grid_cache is None or not np.array_equal(self._grid_cache[0], codes):
            self._grid_cache = (codes.copy(), render_cells(codes, rect.size))
        self.screen.blit(self._grid_cache[1], rect)
        if cell >= GRID_LINE_MIN_CELL:
            draw_grid_lines(self.screen, rect, codes.shape)
        pygame.draw.rect(self.screen, TEXT, rect.inflate(2, 2), 1)

    def _draw_button(self, button):
        enabled, selected = button.is_enabled(), button.is_selected()
        fill = BUTTON_SELECTED if selected else BUTTON if enabled else BUTTON_DISABLED
        pygame.draw.rect(self.screen, fill, button.rect, border_radius=4)
        pygame.draw.rect(self.screen, BORDER, button.rect, 1, border_radius=4)
        color = SELECTED_TEXT if selected else TEXT if enabled else MUTED
        self._blit_text(button.text(), "body", button.rect.center, True, color)

    def _draw_legend(self):
        column = PANEL.w // 3
        for i, (name, rgb) in enumerate(zip(CELL_NAMES, CELL_RGB.tolist())):
            x = PANEL.x + (i % 3) * column
            y = self.legend_y + (i // 3) * 24
            swatch = pygame.Rect(x, y, 16, 16)
            pygame.draw.rect(self.screen, rgb, swatch)
            pygame.draw.rect(self.screen, BORDER, swatch, 1)
            self._blit_text(name, "body", (x + 22, y + 1), False, TEXT)

    def _blit_text(self, text, font, pos, centred, color):
        image = self.fonts[font].render(text, True, color)
        self.screen.blit(image, image.get_rect(**{"center" if centred else "topleft": pos}))

    async def run(self):
        # async + `await asyncio.sleep(0)` each frame lets this same loop run both
        # on the desktop and in the browser under pygbag (WebAssembly).
        clock = pygame.time.Clock()
        while self.running:
            dt = min(clock.tick(FPS) / 1000, MAX_FRAME_TIME)
            # Update before reading input: after a Start click this frame draws
            # "Searching", and the search itself (slow for DFS on 500x500)
            # runs at the next update.
            self.session.update(dt)
            for event in pygame.event.get():
                self.handle_event(event)
            self.draw()
            pygame.display.flip()
            await asyncio.sleep(0)
        pygame.quit()


async def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))  # mazes/ is relative
    await App().run()


if __name__ == "__main__":
    asyncio.run(main())
