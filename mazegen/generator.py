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