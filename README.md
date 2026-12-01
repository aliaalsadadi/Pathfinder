<h1 align="center">🧭 Pathfinder</h1>

<p align="center">
  <b>BFS · DFS · A*</b> search on 2D grid mazes - watch the algorithms think.
</p>

<p align="center">
  <img src="runs/astar_manhattan/maze_100_d30_0.gif" width="440" alt="A* searching a 100x100 maze">
</p>

<p align="center">
  <i>A* (Manhattan) driving straight for the goal on a 100×100 maze.</i>
</p>

Pathfinder implements and compares four classic search strategies on randomly
generated, guaranteed-solvable mazes. It records three metrics for every run -
**nodes explored**, **execution time**, and **path length** - renders each
solution as a PNG and a step-by-step GIF, and ships an **interactive game** you
can play in the browser or on the desktop.

> Start is the top-left corner (green), goal is the bottom-right (red). Every
> move costs 1, so the shortest path has the fewest cells. Walls are black,
> explored cells light blue, and the final path orange.

---

## 🎬 See it think

The same **100×100** maze solved four ways - the difference is immediately visual:

<table>
<tr>
  <td align="center"><img src="runs/bfs/maze_100_d30_0.gif" width="300"><br><b>BFS</b><br><sub>floods outward evenly</sub></td>
  <td align="center"><img src="runs/dfs/maze_100_d30_0.gif" width="300"><br><b>DFS</b><br><sub>dives deep and wanders</sub></td>
</tr>
<tr>
  <td align="center"><img src="runs/astar_manhattan/maze_100_d30_0.gif" width="300"><br><b>A* (Manhattan)</b><br><sub>locked on the goal - tight &amp; fast</sub></td>
  <td align="center"><img src="runs/astar_euclidean/maze_100_d30_0.gif" width="300"><br><b>A* (Euclidean)</b><br><sub>weak heuristic - spreads out like BFS</sub></td>
</tr>
</table>

Notice how **A\* (Euclidean)** explores a much wider band than Manhattan - a direct,
visual demonstration that the weaker heuristic is far less efficient. `main.py`
writes one of these GIFs next to every PNG it generates - see [`runs/`](runs/).

---

## 🎮 There's a game!

`game.py` is a full interactive **pygame** app: pick a grid size, **draw your own
maze** (or generate a random one), choose an algorithm, and watch it search -
with play / pause, speed control, and a live readout of explored count, path
length and run time.

<table>
<tr>
<td>

**▶ Play in your browser** - the game is compiled to WebAssembly with
[pygbag](https://pypi.org/project/pygbag/) and deployed to GitHub Pages:

### 👉 https://aliaalsadadi.github.io/Pathfinder/

No install needed - build a maze and hit **Start**.

</td>
</tr>
</table>

**Or run it locally:**

```bash
python game.py
```

The control panel follows four steps: **1.** grid size (5×5 → 100×100) ·
**2.** build the maze (Wall / Erase / move Start / Goal, Clear, Random, or Load a
benchmark maze) · **3.** algorithm · **4.** Start, then replay the search at any
speed.

| Shortcut | Action |
| --- | --- |
| `Space` | Start / pause |
| `R` | Reset (keeps the maze) |
| `Esc` | Quit |
| Left-drag | Use selected tool |
| Right-drag | Erase walls |

See [`web/README.md`](web/README.md) for how the browser build is produced and
deployed.

---

## 🧠 The algorithms

| Algorithm | Strategy | Optimal path? | Idea |
| --- | --- | :---: | --- |
| **BFS** | FIFO queue | ✅ | Explores by distance from start - always finds the shortest path, but explores a wide area. |
| **DFS** | LIFO stack | ❌ | Follows one branch as deep as possible. Finds *a* path, usually a very long one. |
| **A\* (Manhattan)** | priority queue, `f = g + h` | ✅ | Informed search with the exact grid-distance heuristic - optimal **and** tightly focused. |
| **A\* (Euclidean)** | priority queue, `f = g + h` | ✅ | Same, but straight-line distance underestimates on a 4-connected grid, so it's a *weak* heuristic. |

All four share the same neighbour-expansion logic; only the frontier data
structure (and heuristic) changes.

---

## 📊 Results

Benchmarked on **30 mazes** - sizes 10 → 500, five random mazes each, 30 % wall
density. Values below are the **mean over the five mazes** of each size. Full data
in [`runs/results.csv`](runs/results.csv).

### Nodes explored - *lower is better*

| Size | BFS | DFS | A\* Manhattan | A\* Euclidean |
| --- | ---: | ---: | ---: | ---: |
| 10×10 | 69 | 51 | **48** | 54 |
| 20×20 | 274 | 151 | **170** | 215 |
| 50×50 | 1,696 | 1,179 | **681** | 1,269 |
| 100×100 | 6,865 | 3,999 | **2,146** | 5,565 |
| 200×200 | 27,446 | 15,674 | **6,851** | 23,009 |
| 500×500 | 171,936 | 90,547 | **24,693** | 147,858 |

### Execution time (ms) - *lower is better*

| Size | BFS | DFS | A\* Manhattan | A\* Euclidean |
| --- | ---: | ---: | ---: | ---: |
| 10×10 | 0.1 | 0.1 | 0.2 | 0.2 |
| 50×50 | 0.8 | 0.9 | 1.3 | 1.6 |
| 100×100 | 4.0 | 6.8 | 7.7 | 9.0 |
| 200×200 | 13.8 | 231.3 | **14.3** | 35.4 |
| 500×500 | 528.7 | 8,868.4 | **74.9** | 625.2 |

### Path length - *lower is better (BFS & A\* are optimal)*

| Size | BFS | DFS | A\* Manhattan | A\* Euclidean |
| --- | ---: | ---: | ---: | ---: |
| 50×50 | **101** | 437 | **101** | **101** |
| 100×100 | **201** | 1,491 | **201** | **201** |
| 200×200 | **403** | 5,650 | **403** | **403** |
| 500×500 | **1,001** | 35,200 | **1,001** | **1,001** |

<p align="center">
  <img src="report/charts/chart_explored.png" width="32%">
  <img src="report/charts/chart_time.png" width="32%">
  <img src="report/charts/chart_path.png" width="32%">
</p>

> ### 🏆 Headline (500×500)
> **A\* (Manhattan) explores ~7× fewer cells than BFS (24.7k vs 172k) and finishes
> ~7× faster - returning the exact same optimal 1,001-cell path.** DFS reaches the
> goal but its path is **35× longer** than optimal.

> ### 🔍 The heuristic is what matters
> A\* with **Euclidean** distance explores nearly as many cells as BFS (148k vs
> 172k) and is actually **slower than BFS** at 500×500 - a weak heuristic can lose
> to plain uninformed search. The win isn't "A\* vs BFS"; it's *a good heuristic
> vs a bad one.* (Nodes explored is the environment-independent metric; absolute
> times depend on machine and interpreter.)

---

## 🖼️ Gallery - one maze, every algorithm

<table>
<tr>
  <td align="center"><img src="runs/raw/maze_50_d30_0.png" width="210"><br><sub>Raw maze</sub></td>
  <td align="center"><img src="runs/bfs/maze_50_d30_0.png" width="210"><br><sub>BFS - explored 1,744</sub></td>
  <td align="center"><img src="runs/dfs/maze_50_d30_0.png" width="210"><br><sub>DFS - path 371</sub></td>
</tr>
<tr>
  <td align="center"><img src="runs/astar_manhattan/maze_50_d30_0.png" width="210"><br><sub>A* Manhattan - explored 809</sub></td>
  <td align="center"><img src="runs/astar_euclidean/maze_50_d30_0.png" width="210"><br><sub>A* Euclidean - explored 1,410</sub></td>
  <td align="center"><sub>Small A* mazes also print per-cell <code>f</code>-values.</sub></td>
</tr>
</table>

---

## 🚀 Run it yourself

```bash
pip install -r requirements.txt

# Benchmark: solve every maze in mazes/ with every algorithm,
# write runs/results.csv, and render PNGs + GIFs.
python main.py                          # animate mazes up to 100x100 (default)
python main.py --animate-max-size 500   # animate every size (slower, large GIFs)
python main.py --no-animate             # PNGs + CSV only

# Interactive game
python game.py

# Regenerate the benchmark mazes (optional)
python maze.py
```

---

## 📁 Project structure

```
bfs.py, dfs.py, astar.py     the search algorithms
heurstics.py, dirs.py        heuristics + 4-neighbour moves
maze.py                      maze generation / load / save
main.py                      benchmark runner -> runs/results.csv + images
viz.py                       PNG + GIF rendering (matplotlib)
game.py                      interactive pygame game
web/                         pygbag build -> static site for GitHub Pages
runs/                        PNGs, GIFs and results.csv per algorithm
mazes/                       benchmark mazes (10x10 … 500x500)
report/                      full write-up (DOCX/PDF) + charts
```

---

## ✨ Takeaways

- **BFS** guarantees the shortest path but explores the most - slow and
  memory-heavy on big grids.
- **DFS** reaches the goal while exploring somewhat fewer cells, but its paths are
  wildly non-optimal - unusable when path quality matters.
- **A\* (Manhattan)** is the best overall: optimal path, fewest cells explored,
  fastest at scale.
- **Heuristic quality decides everything** - swap Manhattan for Euclidean and A\*
  degrades to BFS-like behaviour.

*Course project for Intelligent Systems - full write-up in [`report/`](report/).*
