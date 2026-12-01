"""A-Maze-ing: python3 a_maze_ing.py <config_file>."""

import sys

from maze_config import ConfigError, ConfigReader
from maze_output import write_maze
from mazegen.generator import MazeGenerator
from maze_display import run_menu


def main() -> int:
    """Run the program and return the exit status (0 = success)."""
    if len(sys.argv) != 2:
        print(f"usage: python3 {sys.argv[0]} <config_file>", file=sys.stderr)
        return 1
    try:
        config = ConfigReader(sys.argv[1]).read()
    except ConfigError as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1

    generator = MazeGenerator(config.width, config.height, config.seed)
    if not generator.place_pattern():
        print("Error: the maze is too small for the '42' pattern, "
              "generating it without the pattern", file=sys.stderr)
    for name, (x, y) in (("ENTRY", config.entry), ("EXIT", config.exit)):
        if generator.is_blocked(x, y):
            print(f"Error: {name}={x},{y} is on the '42' pattern, "
                  f"choose another cell", file=sys.stderr)
            return 1

    generator.generate(config.perfect, *config.entry)
    if not config.perfect and generator.count_loops() < 2:
        print("Error: the maze is too small for a Pac-Man board (it needs "
              "at least two loops), use PERFECT=True or a bigger maze",
              file=sys.stderr)
        return 1
    try:
        solution = generator.shortest_path(config.entry, config.exit)
        write_maze(config.output_file, generator, config.entry,
                   config.exit, solution)
    except (ValueError, OSError) as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1
    run_menu(generator, config.entry, config.exit, config.perfect,
             config.output_file)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        sys.exit(130)
