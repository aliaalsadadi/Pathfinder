# Pathfinder

## Animation

Besides the static PNG, `main.py` saves an animation of every search next to it:

```
runs/<algorithm>/<maze>.png   static result (unchanged)
runs/<algorithm>/<maze>.gif   step-by-step animation
runs/<algorithm>/<maze>.mp4   only if ffmpeg is installed
```

The animation uses the same colours as the PNGs. Explored cells turn blue in the
order the algorithm visited them, then the path is drawn in orange from the start
(green) to the goal (red). On large mazes several cells appear per frame, so each
animation stays around 150-300 frames. The A* GIFs show colours only, without the
f-value numbers printed on the A* PNGs.

```bash
python main.py                          # animate mazes up to 100x100 (default)
python main.py --animate-max-size 500   # animate every size (slower, ~10 MB GIFs at 500x500)
python main.py --no-animate             # only PNGs and results.csv, as before
```

The defaults are `ANIMATE` and `ANIMATE_MAX_SIZE` at the top of `main.py`. GIFs
are written with Pillow (already in `requirements.txt`), so ffmpeg is optional.
Animations are rendered after each search has been timed, so `runs/results.csv`
is not affected.

## Game

`game.py` is an interactive version in pygame (listed in `requirements.txt`):
build a maze, choose an algorithm and watch it search step by step. Run it
from the repository folder:

```bash
python game.py
```

The panel on the right follows the four steps:

1. **Grid size** - `-` / `+` picks 5x5 up to 100x100. A new size starts an
   empty grid.
2. **Build the maze** - left-drag uses the selected tool: **Wall** draws walls,
   **Erase** removes them, **Start** / **Goal** move the start (green) or goal
   (red) cell. Right-drag always erases. **Clear** removes all walls,
   **Random** makes a solvable maze with about 30% walls, and `<` / `>` +
   **Load** opens a maze from `mazes/` (including the 200x200 and 500x500
   benchmark mazes).
3. **Algorithm** - BFS, DFS, A* Manhattan or A* Euclidean.
4. **Start** - the algorithm runs once, then its explored cells are replayed in
   visit order and the path is drawn from start to goal. **Pause** / **Resume**,
   **Reset** (clears the result, keeps the maze) and the speed in cells per
   second control the replay.

The panel shows the status (Ready, Searching, Paused, Path found or No path
found), the explored count, the path length and the algorithm's run time.
The maze can't be edited during a search; editing after it finishes clears the
result. Colours are the same as in the PNGs.

| Shortcut   | Action          |
| ---------- | --------------- |
| Space      | Start / pause   |
| R          | Reset           |
| Esc        | Quit            |
| Right-drag | Erase walls     |

The counts match `runs/results.csv`: loading `maze_50_d30_0` gives path / explored
101 / 1744 for BFS, 371 / 1455 for DFS, 101 / 809 for A* Manhattan and
101 / 1410 for A* Euclidean.
