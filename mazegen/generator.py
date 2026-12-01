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

    def generate(self, perfect: bool = True,
                 start_x: int = 0, start_y: int = 0) -> None:
        """Carve a perfect maze with the recursive backtracker algorithm.

        The algorithm walks randomly from cell to cell, breaking walls.
        When it gets stuck it goes back until it finds a new way.
        Cells in the blocked set are never touched.

        Args:
            perfect: True for a perfect maze. False turns the result
                into a Pac-Man board (loops, almost no dead-end).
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

        if not perfect:
            self._make_playable()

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
        left = self.width // 2 - pattern_w // 2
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

    def _closed_walls(self, x: int, y: int) -> int:
        """Return how many of the four walls of (x, y) are closed."""
        return bin(self._grid[y][x]).count("1")

    def _is_dead_end(self, x: int, y: int) -> bool:
        """Return True if (x, y) is a free cell with a single opening."""
        return (x, y) not in self._blocked and self._closed_walls(x, y) == 3

    def _openable(self, x: int, y: int) -> list[int]:
        """Return the closed walls of (x, y) that may be opened.

        A wall may be opened if the neighbour behind it exists, is not
        part of the "42" pattern, and opening it creates no 3x3 room.

        Args:
            x: Column index of the cell.
            y: Row index of the cell.

        Returns:
            A list of directions (NORTH, EAST, SOUTH, WEST).
        """
        result: list[int] = []
        for direction, (dx, dy, _) in DIRECTIONS.items():
            nx, ny = x + dx, y + dy
            if not self._grid[y][x] & direction:
                continue
            if not self._in_bounds(nx, ny) or (nx, ny) in self._blocked:
                continue
            if self._opens_big_room(x, y, direction):
                continue
            result.append(direction)
        return result

    def _opens_big_room(self, x: int, y: int, direction: int) -> bool:
        """Tell if opening one wall would create a fully open 3x3 area.

        The grid is not changed: the wall is only treated as open while
        the 3x3 blocks around it are checked (subject: corridors can't
        be wider than 2 cells).

        Args:
            x: Column index of the cell.
            y: Row index of the cell.
            direction: The wall that would be opened.

        Returns:
            True if a 3x3 block would have no inner wall left.
        """
        dx, dy, _ = DIRECTIONS[direction]
        nx, ny = x + dx, y + dy
        for top in range(min(y, ny) - 2, max(y, ny) + 1):
            for left in range(min(x, nx) - 2, max(x, nx) + 1):
                if (self._in_bounds(left, top)
                        and self._in_bounds(left + 2, top + 2)
                        and self._block_open(left, top, (x, y), (nx, ny))):
                    return True
        return False

    def _block_open(self, left: int, top: int,
                    cell: tuple[int, int], other: tuple[int, int]) -> bool:
        """Return True if the 3x3 block has no closed inner wall.

        The wall between cell and other counts as open.

        Args:
            left: Column of the top-left cell of the block.
            top: Row of the top-left cell of the block.
            cell: One side of the wall being tested.
            other: The other side of that wall.
        """
        pair = {cell, other}
        for row in range(top, top + 3):
            for col in range(left, left + 3):
                if (col < left + 2 and self._grid[row][col] & EAST
                        and pair != {(col, row), (col + 1, row)}):
                    return False
                if (row < top + 2 and self._grid[row][col] & SOUTH
                        and pair != {(col, row), (col, row + 1)}):
                    return False
        return True

    def count_loops(self) -> int:
        """Return the number of independent loops in the maze.

        In a connected maze, loops = open passages - free cells + 1.
        A perfect maze has 0.
        """
        passages = 0
        for y in range(self.height):
            for x in range(self.width):
                if x + 1 < self.width and not self._grid[y][x] & EAST:
                    passages += 1
                if y + 1 < self.height and not self._grid[y][x] & SOUTH:
                    passages += 1
        free = self.width * self.height - len(self._blocked)
        return passages - free + 1

    def _make_playable(self) -> None:
        """Turn the perfect maze into a Pac-Man board.

        Every dead-end gets a second opening, preferably towards another
        dead-end so both disappear at once. Opening walls never
        disconnects the maze, and each opening adds one loop. If fewer
        than two loops exist afterwards (tiny mazes), random extra walls
        are opened.
        """
        dead_ends = [(x, y) for y in range(self.height)
                     for x in range(self.width) if self._is_dead_end(x, y)]
        self._rng.shuffle(dead_ends)
        for x, y in dead_ends:
            if not self._is_dead_end(x, y):
                continue
            options = self._openable(x, y)
            if not options:
                continue
            towards_dead_end = [
                d for d in options
                if self._is_dead_end(x + DIRECTIONS[d][0],
                                     y + DIRECTIONS[d][1])
            ]
            choice = self._rng.choice(towards_dead_end or options)
            self._remove_wall(x, y, choice)

        free = [(x, y) for y in range(self.height)
                for x in range(self.width) if (x, y) not in self._blocked]
        self._rng.shuffle(free)
        for x, y in free:
            if self.count_loops() >= 2:
                break
            options = self._openable(x, y)
            if options:
                self._remove_wall(x, y, self._rng.choice(options))
