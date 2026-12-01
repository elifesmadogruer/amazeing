# mazegen

A reusable maze generator. One class, `MazeGenerator`, builds a random maze
(perfect or Pac-Man style) on a grid of wall bitmasks, can draw a "42" with
fully closed cells, and finds the shortest path between two cells.

No dependency outside the Python standard library. Python 3.10 or later.

## Install

```bash
pip install mazegen-1.0.0-py3-none-any.whl
```

## Basic example

```python
from mazegen import MazeGenerator

maze = MazeGenerator(20, 15, seed=42)
maze.place_pattern()                 # optional "42" in the middle
maze.generate(perfect=True)          # carve the maze
print(maze.shortest_path((0, 0), (19, 14)))   # e.g. "EESSWN..."
```

## Custom parameters

```python
maze = MazeGenerator(width=30, height=20, seed=7)   # seed=None: random
maze.generate(perfect=False)                        # Pac-Man board (loops)
maze.generate(perfect=True, start_x=5, start_y=3)   # custom start cell
```

- `width`, `height`: size in cells, must be positive (`ValueError`
  otherwise).
- `seed`: the same seed gives the same sequence of mazes.
- `perfect`: `True` gives exactly one path between any two cells; `False`
  opens extra walls so there are several loops and few dead-ends, without
  any open 3x3 area.
- `place_pattern()` returns `False` (and blocks nothing) when the maze is
  too small for the "42" (less than 9x7). Call it before `generate()`.

## Accessing the structure

```python
grid = maze.get_grid()          # copy of the rows, grid[y][x] is an int 0-15
walls = maze.get_cell(3, 2)     # one cell (IndexError if outside)
blocked = maze.get_blocked()    # set of (x, y) cells of the "42"
maze.is_blocked(10, 7)          # True if the cell is part of the "42"
loops = maze.count_loops()      # 0 for a perfect maze
```

Each cell is a bitmask of its closed walls:

| Bit | Value | Wall  |
|-----|-------|-------|
| 0   | 1     | North |
| 1   | 2     | East  |
| 2   | 4     | South |
| 3   | 8     | West  |

So `15` (`F`) is a fully closed cell and `0` a cell with no wall.

## Accessing a solution

```python
path = maze.shortest_path((0, 0), (19, 14))
```

Returns the shortest path (breadth-first search) as a string of the letters
`N`, `E`, `S`, `W`. Raises `ValueError` if the two cells are not connected.

## License

MIT, see `LICENSE.md`.
