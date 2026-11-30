"""Core maze generator using a 4-bit wall bitmask per cell."""

import random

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
