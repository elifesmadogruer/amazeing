"""mazegen: a reusable maze generator.

Example:
    from mazegen import MazeGenerator

    maze = MazeGenerator(20, 15, seed=42)
    maze.place_pattern()
    maze.generate(perfect=True)
"""

from .generator import MazeGenerator

__all__ = ["MazeGenerator"]
__version__ = "1.0.0"
