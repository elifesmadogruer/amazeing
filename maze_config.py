"""Configuration reader for A-Maze-ing.

The reader goes through the whole file and collects every problem it
finds so the user can fix them all at once instead of one per run.
"""

import os
from dataclasses import dataclass
Coord = tuple[int, int]

MANDATORY_KEYS: tuple[str, ...] = (
    "WIDTH",
    "HEIGHT",
    "ENTRY",
    "EXIT",
    "OUTPUT_FILE",
    "PERFECT",
)
OPTIONAL_KEYS: tuple[str, ...] = ("SEED",)
MAX_SIDE = 200


class ConfigError(Exception):
    """The configuration cannot be used.

    Attributes:
        problems: Every problem found, one message per item.
    """

    def __init__(self, problems: list[str]) -> None:
        """Store the problems and build a readable message from them."""
        self.problems = problems
        lines = [f" - {problem}" for problem in problems]
        super().__init__("invalid configuration:\n" + "\n".join(lines))


@dataclass(frozen=True)
class MazeConfig:
    """Checked settings, ready to be given to the maze generator.

    Attributes:
        width: Number of cells in one row.
        height: Number of rows.
        entry: Entry cell as (x, y).
        exit: Exit cell as (x, y).
        output_file: Path of the file the maze is written to.
        perfect: True for a perfect maze, False for a Pac-Man board.
        seed: Random seed, or None for a different maze on every run.
    """

    width: int
    height: int
    entry: Coord
    exit: Coord
    output_file: str
    perfect: bool
    seed: int | None = None


class ConfigReader:
    """Turn a KEY=VALUE text file into a MazeConfig.

    Example:
        config = ConfigReader("config.txt").read()
    """

    def __init__(self, path: str) -> None:
        """Prepare a reader for the given file.

        Args:
            path: Path of the configuration file.
        """
        self.path = path
        self.raw: dict[str, tuple[int, str]] = {}
        self.problems: list[str] = []

    def read(self) -> MazeConfig:
        """Read the file, convert every value and check the result.

        Returns:
            The checked configuration.

        Raises:
            ConfigError: If at least one problem was found.
        """
        self._collect_lines()
        if any(key not in self.raw for key in MANDATORY_KEYS):
            raise ConfigError(self.problems)

        before = len(self.problems)
        width = self._whole_number("WIDTH")
        height = self._whole_number("HEIGHT")
        entry = self._coord("ENTRY")
        exit_cell = self._coord("EXIT")
        geometry_parsed = len(self.problems) == before
        perfect = self._flag("PERFECT")
        output_file = self._text("OUTPUT_FILE")
        if output_file and (os.path.realpath(output_file)
                            == os.path.realpath(self.path)):
            self._complain("OUTPUT_FILE", "must not be the config file")
        seed = self._whole_number("SEED") if "SEED" in self.raw else None

        if geometry_parsed:
            self._check_geometry(width, height, entry, exit_cell)
        if self.problems:
            raise ConfigError(self.problems)

        return MazeConfig(width, height, entry, exit_cell,
                          output_file, perfect, seed)

    def _collect_lines(self) -> None:
        """Store each KEY=VALUE line together with its line number."""
        try:
            with open(self.path, encoding="utf-8") as source:
                content = source.read()
        except FileNotFoundError:
            self.problems.append(f"'{self.path}' does not exist")
            return
        except UnicodeDecodeError:
            self.problems.append(f"'{self.path}' is not a UTF-8 text file")
            return
        except OSError as err:
            self.problems.append(f"'{self.path}' cannot be opened "
                                 f"({err.strerror})")
            return

        for line_no, line in enumerate(content.splitlines(), start=1):
            line = line.strip()
            if not line or line[0] == "#":
                continue
            if "=" not in line:
                self.problems.append(f"line {line_no}: no '=' sign "
                                     f"in '{line}'")
                continue

            key, value = (part.strip() for part in line.split("=", 1))
            if key not in MANDATORY_KEYS + OPTIONAL_KEYS:
                self.problems.append(f"line {line_no}: '{key}' is not "
                                     f"a known setting")
            elif key in self.raw:
                first = self.raw[key][0]
                self.problems.append(f"line {line_no}: {key} already "
                                     f"set on line {first}")
            else:
                self.raw[key] = (line_no, value)

        for key in MANDATORY_KEYS:
            if key not in self.raw:
                self.problems.append(f"{key} is mandatory but missing")

    def _complain(self, key: str, message: str) -> None:
        """Record a problem about one setting, with its line number."""
        line_no = self.raw[key][0]
        self.problems.append(f"line {line_no}: {key} {message}")

    def _text(self, key: str) -> str:
        """Return a setting as a non-empty string."""
        value = self.raw[key][1]
        if not value:
            self._complain(key, "is empty")
        return value

    def _whole_number(self, key: str) -> int:
        """Return a setting as an int, or 0 after recording a problem."""
        value = self.raw[key][1]
        try:
            return int(value)
        except ValueError:
            self._complain(key, f"should be a whole number, not '{value}'")
            return 0

    def _coord(self, key: str) -> Coord:
        """Return an 'x,y' setting as (x,y), or (0,0) on a problem."""
        value = self.raw[key][1]
        try:
            x_text, y_text = value.split(",")
            return (int(x_text), int(y_text))
        except ValueError:
            self._complain(key, f"should look like 'x,y' not '{value}'")
            return (0, 0)

    def _flag(self, key: str) -> bool:
        """Return a True/False setting (letter case ignored)."""
        value = self.raw[key][1]
        match value.lower():
            case "true":
                return True
            case "false":
                return False
        self._complain(key, f"should be True or False, not '{value}'")
        return False

    def _check_geometry(self, width: int, height: int,
                        entry: Coord, exit_cell: Coord) -> None:
        """Check sizes and that entry and exit are distinct inner cells."""
        if not (1 <= width <= MAX_SIDE and 1 <= height <= MAX_SIDE):
            self.problems.append(f"maze size {width}x{height} is not "
                                 f"possible (1 to {MAX_SIDE} per side)")
            return
        for key, (x, y) in (("ENTRY", entry), ("EXIT", exit_cell)):
            if not (0 <= x < width and 0 <= y < height):
                self._complain(key, f"({x},{y}) is outside the "
                               f"{width}x{height} maze")
        if entry == exit_cell:
            self.problems.append("ENTRY and EXIT are the same cell")
