"""Configuration reader for A-Maze-ing.

The reader goes through the whole file and collects every problem it
finds, so the user can fix them all at once instead of one per run.
"""

import os

MANDATORY_KEYS: list[str] = [
    "WIDTH", "HEIGHT", "ENTRY", "EXIT", "OUTPUT_FILE", "PERFECT"
]
OPTIONAL_KEYS: list[str] = ["SEED"]
MAX_SIDE = 200


class ConfigError(Exception):
    """Raised when the configuration file cannot be used."""

    def __init__(self, problems: list[str]) -> None:
        """Build one readable message from the list of problems."""
        message = "invalid configuration:"
        for problem in problems:
            message += "\n - " + problem
        super().__init__(message)


class MazeConfig:
    """Checked settings, ready to be given to the maze generator."""

    def __init__(self, width: int, height: int,
                 entry: tuple[int, int], exit: tuple[int, int],
                 output_file: str, perfect: bool,
                 seed: int | None) -> None:
        """Store the settings.

        Args:
            width: Number of cells in one row.
            height: Number of rows.
            entry: Entry cell as (x, y).
            exit: Exit cell as (x, y).
            output_file: File the maze is written to.
            perfect: True for a perfect -maze, False for a Pac-Man board.
            seed: Random seed, or None for a different maze every run.
        """
        self.width = width
        self.height = height
        self.entry = entry
        self.exit = exit
        self.output_file = output_file
        self.perfect = perfect
        self.seed = seed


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
        self.values: dict[str, str] = {}
        self.lines: dict[str, int] = {}
        self.problems: list[str] = []

    def read(self) -> MazeConfig:
        """Read the file, convert every value and check the result.

        Returns:
            The checked configuration.

        Raises:
            ConfigError: If at least one problem was found.
        """
        self._read_file()
        for key in MANDATORY_KEYS:
            if key not in self.values:
                raise ConfigError(self.problems)

        problems_before = len(self.problems)
        width = self._to_number("WIDTH")
        height = self._to_number("HEIGHT")
        entry = self._to_coord("ENTRY")
        exit_cell = self._to_coord("EXIT")
        # No new problem: the four values above were read correctly,
        # so it makes sense to check them against each other.
        if len(self.problems) == problems_before:
            self._check_geometry(width, height, entry, exit_cell)

        perfect = self._to_bool("PERFECT")
        output_file = self._to_text("OUTPUT_FILE")
        self._check_output_file(output_file)

        seed = None
        if "SEED" in self.values:
            seed = self._to_number("SEED")

        if self.problems:
            raise ConfigError(self.problems)
        return MazeConfig(width, height, entry, exit_cell,
                          output_file, perfect, seed)

    def _read_file(self) -> None:
        """Store every KEY=VALUE line of the file with its line number."""
        try:
            with open(self.path, encoding="utf-8") as file:
                content = file.read()
        except FileNotFoundError:
            self.problems.append(f"'{self.path}' does not exist")
            return
        except UnicodeDecodeError:
            self.problems.append(f"'{self.path}' is not a text file")
            return
        except OSError as err:
            self.problems.append(f"'{self.path}' cannot be opened "
                                 f"({err.strerror})")
            return

        line_no = 0
        for line in content.splitlines():
            line_no += 1
            line = line.strip()
            if line == "" or line.startswith("#"):
                continue
            if "=" not in line:
                self.problems.append(f"line {line_no}: no '=' in '{line}'")
                continue

            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip()

            if key not in MANDATORY_KEYS and key not in OPTIONAL_KEYS:
                self.problems.append(f"line {line_no}: '{key}' is not "
                                     f"a known setting")
            elif key in self.values:
                self.problems.append(f"line {line_no}: {key} already "
                                     f"set on line {self.lines[key]}")
            else:
                self.values[key] = value
                self.lines[key] = line_no

        for key in MANDATORY_KEYS:
            if key not in self.values:
                self.problems.append(f"{key} is mandatory but missing")

    def _complain(self, key: str, message: str) -> None:
        """Record a problem about one setting, with its line number."""
        self.problems.append(f"line {self.lines[key]}: {key} {message}")

    def _to_text(self, key: str) -> str:
        """Return a setting as a string; it must not be empty."""
        value = self.values[key]
        if value == "":
            self._complain(key, "is empty")
        return value

    def _to_number(self, key: str) -> int:
        """Return a setting as an int (0 if it is not a number)."""
        value = self.values[key]
        try:
            return int(value)
        except ValueError:
            self._complain(key, f"should be a whole number, not '{value}'")
            return 0

    def _to_coord(self, key: str) -> tuple[int, int]:
        """Return an 'x,y' setting as (x, y) ((0, 0) if it is wrong)."""
        value = self.values[key]
        parts = value.split(",")
        if len(parts) != 2:
            self._complain(key, f"should look like 'x,y', not '{value}'")
            return (0, 0)
        try:
            return (int(parts[0]), int(parts[1]))
        except ValueError:
            self._complain(key, f"should look like 'x,y', not '{value}'")
            return (0, 0)

    def _to_bool(self, key: str) -> bool:
        """Return a True/False setting (upper or lower case)."""
        value = self.values[key]
        if value.lower() == "true":
            return True
        if value.lower() == "false":
            return False
        self._complain(key, f"should be True or False, not '{value}'")
        return False

    def _check_geometry(self, width: int, height: int,
                        entry: tuple[int, int],
                        exit_cell: tuple[int, int]) -> None:
        """Check the size, and that entry and exit are distinct cells."""
        if width < 1 or width > MAX_SIDE or height < 1 or height > MAX_SIDE:
            self.problems.append(f"maze size {width}x{height} is not "
                                 f"possible (1 to {MAX_SIDE} per side)")
            return
        if not self._inside(entry, width, height):
            self._complain("ENTRY", f"{entry} is outside the "
                           f"{width}x{height} maze")
        if not self._inside(exit_cell, width, height):
            self._complain("EXIT", f"{exit_cell} is outside the "
                           f"{width}x{height} maze")
        if entry == exit_cell:
            self.problems.append("ENTRY and EXIT are the same cell")

    def _inside(self, cell: tuple[int, int], width: int,
                height: int) -> bool:
        """Return True if the cell is inside a width x height maze."""
        x, y = cell
        return 0 <= x < width and 0 <= y < height

    def _check_output_file(self, output_file: str) -> None:
        """Refuse an output file that is the config file itself.

        The paths are made absolute first, so "config.txt" and
        "./config.txt" are seen as the same file.
        """
        if output_file == "":
            return
        if os.path.realpath(output_file) == os.path.realpath(self.path):
            self._complain("OUTPUT_FILE", "must not be the config file")
