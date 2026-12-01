"""Core maze generator using a 4-bit wall bitmask per cell."""

import random
from collections import deque

NORTH = 1
EAST = 2
SOUTH = 4
WEST = 8
ALL_WALLS = NORTH | EAST | SOUTH | WEST

DIRECTIONS: dict[int, tuple[int, int, int]] = {
    NORTH: (0, -1, SOUTH),
    EAST: (1, 0, WEST),
    SOUTH: (0, 1, NORTH),
    WEST: (-1, 0, EAST),
}

DIRECTION_LETTERS: dict[int, str] = {
    NORTH: "N",
    EAST: "E",
    SOUTH: "S",
    WEST: "W",
}

# "42" as drawn in the subject (p. 9), made of fully closed cells ('#').
# The empty middle column keeps the centre of the maze open, and no '.'
# is enclosed by '#' cells, so the pattern never cuts the maze apart.
PATTERN_42: tuple[str, ...] = (
    "#...###",
    "#.....#",
    "###.###",
    "..#.#..",
    "..#.###",
)
PATTERN_MARGIN = 1


class MazeGenerator:
    """Generate and manage a maze stored as a grid of wall bitmasks.

    Each cell is an int between 0 and 15. Bit 0 is North, bit 1 East,
    bit 2 South and bit 3 West. A bit set to 1 means the wall is closed.

    Attributes:
        width: Number of columns.
        height: Number of rows.
        seed: Seed used for reproducible generation, or None.
    """

    def __init__(self, width: int, height: int,
                 seed: int | None = None) -> None:
        """Initialize the generator with every wall closed.

        Args:
            width: Number of columns, must be positive.
            height: Number of rows, must be positive.
            seed: Optional seed. The same seed gives the same maze.

        Raises:
            ValueError: If width or height is not positive.
        """
        if width <= 0 or height <= 0:
            raise ValueError("width and height must be positive")
        self.width = width
        self.height = height
        self.seed = seed
        self._rng = random.Random(seed)
        self._grid: list[list[int]] = [
            [ALL_WALLS for _ in range(width)]
            for _ in range(height)
        ]
        self._blocked: set[tuple[int, int]] = set()

    def _in_bounds(self, x: int, y: int) -> bool:
        """Return True if the cell (x, y) is inside the grid.

        Args:
            x: Column index.
            y: Row index.

        Returns:
            True if the cell exists, False otherwise.
        """
        return 0 <= x < self.width and 0 <= y < self.height

    def _remove_wall(self, x: int, y: int, direction: int) -> None:
        """Open the wall between (x, y) and its neighbour on both sides.

        Removing the wall from both cells keeps neighbouring cells
        coherent: if (x, y) has no east wall, (x + 1, y) has no west wall.

        Args:
            x: Column index of the cell.
            y: Row index of the cell.
            direction: One of NORTH, EAST, SOUTH, WEST.

        Raises:
            ValueError: If the cell or its neighbour is outside the grid.
        """
        dx, dy, opposite = DIRECTIONS[direction]
        nx, ny = x + dx, y + dy
        if not self._in_bounds(x, y) or not self._in_bounds(nx, ny):
            raise ValueError("cannot remove an outer wall")
        if (x, y) in self._blocked or (nx, ny) in self._blocked:
            raise ValueError("cannot open a wall of the '42' pattern")
        self._grid[y][x] &= ~direction
        self._grid[ny][nx] &= ~opposite

    def get_cell(self, x: int, y: int) -> int:
        """Return the wall bitmask of the cell (x, y).

        Args:
            x: Column index.
            y: Row index.

        Returns:
            An int between 0 and 15.

        Raises:
            IndexError: If (x, y) is outside the grid.
        """
        if not self._in_bounds(x, y):
            raise IndexError(f"cell ({x}, {y}) is outside the grid")
        return self._grid[y][x]

    def get_grid(self) -> list[list[int]]:
        """Return a copy of the grid, row by row.

        Returns:
            A new list of rows, so changing it does not affect the maze.
        """
        return [row[:] for row in self._grid]

    def _unvisited_neighbours(self, x: int, y: int,
                              visited: set[tuple[int, int]]) -> list[int]:
        """Return the directions that lead to a free, unvisited cell.

        Args:
            x: Column index of the current cell.
            y: Row index of the current cell.
            visited: Cells already carved by the algorithm.

        Returns:
            A list of directions (NORTH, EAST, SOUTH, WEST).
        """
        result = []
        for direction in DIRECTIONS:
            dx, dy, _ = DIRECTIONS[direction]
            nx = x + dx
            ny = y + dy
            if not self._in_bounds(nx, ny):
                continue
            if (nx, ny) in self._blocked:
                continue
            if (nx, ny) in visited:
                continue
            result.append(direction)
        return result

    def generate(self, start_x: int = 0, start_y: int = 0) -> None:
        """Carve a perfect maze with the recursive backtracker algorithm.

        The algorithm walks randomly from cell to cell, breaking walls.
        When it gets stuck it goes back until it finds a new way.
        Cells in the blocked set are never touched.

        Args:
            start_x: Column of the starting cell.
            start_y: Row of the starting cell.

        Raises:
            ValueError: If the starting cell is outside or blocked.
        """
        if not self._in_bounds(start_x, start_y):
            raise ValueError("start cell is outside the grid")
        if (start_x, start_y) in self._blocked:
            raise ValueError("start cell is blocked")

        self._grid = [
            [ALL_WALLS for _ in range(self.width)]
            for _ in range(self.height)
        ]
        self._rng = random.Random(self.seed)

        visited = {(start_x, start_y)}
        stack = [(start_x, start_y)]

        while stack:
            x, y = stack[-1]
            options = self._unvisited_neighbours(x, y, visited)

            if not options:
                stack.pop()
                continue

            direction = self._rng.choice(options)
            self._remove_wall(x, y, direction)

            dx, dy, _ = DIRECTIONS[direction]
            nx = x + dx
            ny = y + dy
            visited.add((nx, ny))
            stack.append((nx, ny))

    def place_pattern(self) -> bool:
        """Block the cells that draw "42" in the middle of the maze.

        Blocked cells keep their four walls closed: the generation must
        skip them. Call this before generating the maze.

        Returns:
            True if the pattern was placed, False if the maze is too
            small for it (then no cell is blocked).
        """
        pattern_w = len(PATTERN_42[0])
        pattern_h = len(PATTERN_42)
        if (self.width < pattern_w + 2 * PATTERN_MARGIN
                or self.height < pattern_h + 2 * PATTERN_MARGIN):
            return False
        left = (self.width - pattern_w) // 2
        top = (self.height - pattern_h) // 2
        self._blocked = {
            (left + col, top + row)
            for row, line in enumerate(PATTERN_42)
            for col, mark in enumerate(line)
            if mark == "#"
        }
        return True

    def is_blocked(self, x: int, y: int) -> bool:
        """Return True if (x, y) is a cell of the "42" pattern.

        Args:
            x: Column index.
            y: Row index.

        Returns:
            True for a pattern cell, False otherwise.
        """
        return (x, y) in self._blocked

    def get_blocked(self) -> set[tuple[int, int]]:
        """Return a copy of the "42" pattern cells as (x, y) pairs."""
        return set(self._blocked)

    def _can_move(self, x: int, y: int, direction: int) -> bool:
        """Return True if there is no wall on that side of (x, y).

        Args:
            x: Column index.
            y: Row index.
            direction: One of NORTH, EAST, SOUTH, WEST.

        Returns:
            True if the wall is open and the neighbour is inside the grid.
        """
        dx, dy, _ = DIRECTIONS[direction]
        if not self._in_bounds(x + dx, y + dy):
            return False
        return not self._grid[y][x] & direction

    def shortest_path(self, start: tuple[int, int],
                      end: tuple[int, int]) -> str:
        """Find the shortest path from start to end with BFS.

        Args:
            start: Entry cell as (x, y).
            end: Exit cell as (x, y).

        Returns:
            The path as letters N, E, S, W, for example "EESWN".

        Raises:
            ValueError: If there is no path between the two cells.
        """
        came_from: dict[tuple[int, int], tuple[tuple[int, int], int]] = {}
        queue = deque([start])
        seen = {start}

        while queue:
            x, y = queue.popleft()
            if (x, y) == end:
                break
            for direction, (dx, dy, _) in DIRECTIONS.items():
                nxt = (x + dx, y + dy)
                if nxt in seen or not self._can_move(x, y, direction):
                    continue
                seen.add(nxt)
                came_from[nxt] = ((x, y), direction)
                queue.append(nxt)

        if end not in seen:
            raise ValueError(f"no path from {start} to {end}")

        letters: list[str] = []
        cell = end
        while cell != start:
            cell, direction = came_from[cell]
            letters.append(DIRECTION_LETTERS[direction])
        return "".join(reversed(letters))