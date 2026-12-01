"""Build (or serve) the static web version of the game with pygbag.

    python build_web.py          # build only  -> web/build/web/  (static site)
    python build_web.py serve    # build + serve at http://localhost:8000

Run with CPython (not PyPy); pygbag targets CPython. It copies game.py and the
pure-Python modules it imports next to main.py (pygbag packages this whole folder
into the browser's virtual filesystem), then invokes pygbag.
"""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

# The pure-Python modules the game imports. All dependency-free (no matplotlib,
# no numpy-at-import); numpy and pygame are provided by the pygbag runtime.
MODULES = ["bfs.py", "dfs.py", "astar.py", "heurstics.py", "dirs.py", "maze.py"]

# A few small mazes bundled so the "Load" button works in the browser. Kept small
# (10x10) to keep the download tiny; the Random button covers everything else.
MAZES = [f"maze_10_d30_{i}" for i in range(5)]


def main():
    for name in MODULES:
        shutil.copy(ROOT / name, HERE / name)
    # pygbag requires the entry file to be main.py and to contain the canonical
    # `async def main(): ... ; asyncio.run(main())` pattern at top level. game.py
    # already has exactly that, so the entry *is* game.py, copied to main.py.
    shutil.copy(ROOT / "game.py", HERE / "main.py")

    # Bundle the chosen mazes into web/mazes/ (pygbag packs the whole folder tree).
    (HERE / "mazes").mkdir(exist_ok=True)
    for name in MAZES:
        shutil.copy(ROOT / "mazes" / f"{name}.txt", HERE / "mazes" / f"{name}.txt")

    serve = len(sys.argv) > 1 and sys.argv[1] == "serve"
    cmd = [sys.executable, "-m", "pygbag"]
    cmd += ["main.py"] if serve else ["--build", "main.py"]
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, cwd=HERE, check=True)
    if not serve:
        print("\nStatic site written to:", HERE / "build" / "web")


if __name__ == "__main__":
    main()
