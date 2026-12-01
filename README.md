*This project has been created as part of the 42 curriculum by edogruer, mutalay.*

# A-Maze-ing

## Description

A-Maze-ing is a maze generator written in Python. It reads a small
configuration file, generates a random maze, writes it to a file using one
hexadecimal digit per cell, and shows it in the terminal with an interactive
menu.

Two kinds of mazes can be generated:

- **Perfect maze** (`PERFECT=True`): exactly one path between any two cells,
  no loops at all.
- **Pac-Man board** (`PERFECT=False`): every corridor is reachable, the four
  corners and the centre are open, there are many independent loops and
  **no real dead-end at all** (bonus, see below).

Every maze contains a visible "42" drawn with fully closed cells, the same
seed always gives the same maze, and the generation code is packaged as a
reusable Python module (`mazegen`).

## Instructions

Requirements: Python 3.10 or later.

```bash
make install    # create .venv and install flake8, mypy and build
make run        # python3 a_maze_ing.py config.txt
make debug      # run the program with pdb
make lint       # flake8 + mypy (subject flags)
make lint-strict
make build      # rebuild mazegen-1.0.0-py3-none-any.whl at the repo root
make clean      # remove caches and build folders
make shell      # open a shell inside .venv (type exit to leave)
```

`run`, `debug`, `lint`, `lint-strict`, `build` and `shell` create `.venv`
and install the tools first if that was not done yet. They use the tools
inside `.venv` directly, so there is no need to activate it.

Or directly:

```bash
python3 a_maze_ing.py config.txt
```

The menu then offers:

1. Re-generate a new maze (the output file is updated too)
2. Show / Hide the shortest path
3. Rotate the wall colours
4. Rotate the "42" colours
5. Quit

Invalid choices only print a message; Ctrl+C and Ctrl+D quit cleanly.

The output file can be checked with the analyzer provided with the subject:

```bash
python3 maze_analyzer.py maze.txt
```

## Bonus

**No dead-end board**: with `PERFECT=False` the braiding step gives every
dead-end a second opening, so the board is perfectly braided and a chased
player is never trapped. The analyzer confirms it:

```bash
python3 maze_analyzer.py maze.txt --max-dead-ends 0
```

The only single-opening cells left are the ones enclosed by the "42"
pattern itself, which the analyzer reports as "enclosed" and tolerates.
We checked 70 boards (sizes from 3x2 to 200x200, 10 seeds each): all of
them are reported as "bonus-grade (perfectly braided)".

## Configuration file

One `KEY=VALUE` pair per line. Empty lines and lines starting with `#` are
ignored. Spaces around the key and the value are allowed.

| Key | Mandatory | Format | Example |
|---|---|---|---|
| `WIDTH` | yes | whole number, 1 to 200 | `WIDTH=20` |
| `HEIGHT` | yes | whole number, 1 to 200 | `HEIGHT=15` |
| `ENTRY` | yes | `x,y`, inside the maze | `ENTRY=0,0` |
| `EXIT` | yes | `x,y`, inside the maze, different from `ENTRY` | `EXIT=19,14` |
| `OUTPUT_FILE` | yes | file name, not the config file itself | `OUTPUT_FILE=maze.txt` |
| `PERFECT` | yes | `True` or `False` (any letter case) | `PERFECT=True` |
| `SEED` | no | whole number; without it every run is different | `SEED=42` |

Our choices:

- Unknown keys and keys written twice are errors (a typo like `WIDHT` is
  caught instead of being silently ignored).
- The whole file is checked before stopping, and **every** problem is
  listed with its line number, so the user can fix them all at once.
- The size is limited to 200 cells per side: bigger mazes do not fit in a
  terminal and could run out of memory.
- `ENTRY` and `EXIT` cannot be on the "42" pattern.
- If the maze is too small for the "42" pattern (less than 9x7), an error
  message is printed and the maze is generated without it.
- With `PERFECT=False`, a maze too small to hold two loops is refused with a
  clear message.

## Output file

One hexadecimal digit per cell, one row per line. A bit set to 1 means the
wall is closed: bit 0 North, bit 1 East, bit 2 South, bit 3 West (so `F` is
a fully closed cell, used by the "42"). After an empty line come the entry
`x,y`, the exit `x,y` and the shortest path written with `N`, `E`, `S`, `W`.

## Maze generation algorithm

1. **"42" pattern**: the cells of the "42" drawn in the subject (7x5) are
   reserved in the middle of the maze, with at least one free cell around
   them. They keep their four walls and are never visited.
   The pattern is placed so that its empty middle column is always on
   column `WIDTH // 2`, so the centre cell `(WIDTH // 2, HEIGHT // 2)`,
   where a Pac-Man player starts, is never part of the "42".
2. **Recursive backtracker** (randomized depth-first search, with an
   explicit stack): start from the entry, move to a random unvisited
   neighbour while breaking the wall between them, and go back when there
   is no unvisited neighbour left. The result is a spanning tree of the
   free cells, which is exactly a perfect maze.
3. **Braiding** (only with `PERFECT=False`): every dead-end gets a second
   opening, preferably towards another dead-end so both disappear with one
   wall. Before a wall is opened, we check without changing the grid that
   no fully open 3x3 area would appear. Opening walls never disconnects the
   maze, and each opening adds exactly one loop
   (`loops = open passages - free cells + 1`).
4. **Shortest path**: breadth-first search from the entry to the exit.

### Why this algorithm

- It is the simplest algorithm that always gives a perfect maze, and it is
  easy to explain and to debug step by step.
- Its long, winding corridors make interesting mazes.
- The Pac-Man mode reuses it: we start from a perfect maze (connected, so
  every corridor is reachable) and only open walls, which keeps the
  connectivity and adds the loops the mode needs.
- Using an explicit stack instead of recursion avoids Python's recursion
  limit on big mazes.

## Reusable code: the `mazegen` package

The whole generation logic is the `MazeGenerator` class in
`mazegen/generator.py`. It does not depend on the rest of the project
(configuration, output file or display). Its own documentation is
`mazegen/README.md`, which is shipped inside the wheel and used as the
package description.

Install it in another project:

```bash
pip install mazegen-1.0.0-py3-none-any.whl
```

Rebuild it from the sources (in a virtual environment):

```bash
pip install build
python -m build --wheel --outdir .
```

### Usage

```python
from mazegen import MazeGenerator

maze = MazeGenerator(width=20, height=15, seed=42)  # seed=None: random
maze.place_pattern()            # optional "42"; False if the maze is too small
maze.generate(perfect=True)     # or perfect=False for a Pac-Man board
maze.generate(perfect=True, start_x=0, start_y=0)  # custom start cell

grid = maze.get_grid()          # list of rows, grid[y][x] is an int 0-15
walls = maze.get_cell(3, 2)     # bits: 1 North, 2 East, 4 South, 8 West
blocked = maze.get_blocked()    # cells of the "42" pattern
path = maze.shortest_path((0, 0), (19, 14))   # e.g. "EESSWN..."
loops = maze.count_loops()      # 0 for a perfect maze
```

Calling `generate()` again on the same object gives a new maze; creating a
new object with the same seed gives the same sequence of mazes again.

## Project structure

| File | Role |
|---|---|
| `a_maze_ing.py` | entry point: reads the config, generates, writes, shows |
| `maze_config.py` | reads and checks the configuration file |
| `mazegen/generator.py` | `MazeGenerator`: walls, "42", generation, BFS |
| `mazegen/README.md` | documentation of the reusable package (shipped in the wheel) |
| `maze_output.py` | writes the hexadecimal output file |
| `maze_display.py` | terminal drawing (thin lines, rounded corners, ANSI colours) and menu |

## Team and project management

### Roles

- **edogruer**: project setup (Makefile, .gitignore), `MazeGenerator` core
  and wall model, perfect maze generation (recursive backtracker), BFS
  shortest path and output file, Python package and license.
- **mutalay**: configuration reader, "42" pattern placement and size
  checks, Pac-Man mode (braiding, dead-end removal, 3x3 check), terminal display
  and menu, error handling review and README.

Each part was reviewed by the other member through a pull request before
being merged.

### Planning and how it evolved

We split the subject into ten GitHub issues on a project board, in the order
the program runs: setup, configuration, generator core, "42" pattern,
perfect maze, Pac-Man mode, shortest path and output, display, package,
and README. Each issue had its own branch and pull request.

What changed on the way:

- Our first "42" was a custom 9x6 drawing; we switched to the one drawn in
  the subject so the result matches what reviewers expect.
- `generate()` first reset the random generator on every call, so the
  "re-generate" menu option always showed the same maze; we removed it.
- Testing every size with `maze_analyzer.py` showed edge cases we had not
  planned (too small for a Pac-Man board, huge sizes, output file equal to
  the config file), so we added checks for them.

### What worked well and what could be improved

- Worked well: small issues with one branch each, reviewing every pull
  request, and checking each mode with `maze_analyzer.py` on many sizes
  and seeds.
- Could be improved: both of us edited `mazegen/generator.py` at the same
  time, which caused merge conflicts; agreeing earlier on method names
  (like `shortest_path`) and on small things like the final newline of each
  file (flake8 W292) would have saved time.

### Tools

Git and GitHub (issues, project board, pull requests and reviews),
VS Code, flake8, mypy, `maze_analyzer.py`, Poetry / `build` for the
package, and Claude (see below).

## Resources

- Wikipedia, *Maze generation algorithm*:
  https://en.wikipedia.org/wiki/Maze_generation_algorithm
- Jamis Buck, *Maze Generation: Recursive Backtracking*:
  https://weblog.jamisbuck.org/2010/12/27/maze-generation-recursive-backtracking
- Jamis Buck, *Mazes for Programmers* (Pragmatic Bookshelf, 2015), chapter on
  braid mazes
- Wikipedia, *Breadth-first search*:
  https://en.wikipedia.org/wiki/Breadth-first_search
- Wikipedia, *ANSI escape code*: https://en.wikipedia.org/wiki/ANSI_escape_code
- Python documentation (`random`, `typing`, `os.path`):
  https://docs.python.org/3/
- PEP 8 and PEP 257: https://peps.python.org/pep-0008/ ,
  https://peps.python.org/pep-0257/
- Python Packaging User Guide: https://packaging.python.org/
- Choose a License, *MIT*: https://choosealicense.com/licenses/mit/

### How AI was used

- **mutalay** used Claude as a learning resource to break down the subject 
requirements, understand edge cases, and review pull requests for potential 
bugs or readability improvements. The architecture and implementation of the 
configuration reader, "42" pattern placement, Pac-Man braiding logic, terminal 
display, error handling, and `maze_analyzer.py` testing were designed, written, 
and verified manually.
- **edogruer** used Claude to clarify concepts (such as BFS mechanics, Python 
packaging/wheels, Poetry, `__init__.py` exports, and git merge strategies), 
troubleshoot merge conflicts in `mazegen/generator.py`, and debug static analysis 
issues flagged by `flake8` and `mypy` (such as catching a missing grid reset in 
`generate()`). The BFS pathfinding algorithm and output writer were written, 
tested, and integrated manually.

Both team members fully understand the codebase and can explain every design
decision and line of code in detail during evaluation.
