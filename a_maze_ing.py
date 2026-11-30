"""A-Maze-ing: python3 a_maze_ing.py <config_file>."""

import sys

from maze_config import ConfigError, ConfigReader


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
    print(config)
    return 0


if __name__ == "__main__":
    sys.exit(main())
