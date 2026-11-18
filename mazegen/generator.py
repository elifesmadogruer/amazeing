
"""Maze generation module."""

import random
NORTH = 1
EAST = 2
SOUTH = 4
WEST = 8


class MazeGenerator:
    """Generate and manage a maze."""

    def __init__(self,width: int,height: int,seed: int | None = None) -> None:
        """Initialize the maze generator."""
        self.width = width
        self.height = height
        self.seed = seed
        self.random = random.Random(seed)

        self.grid: list[list[int]] = [
            [15 for _ in range(width)]
            for _ in range(height)
        ]
