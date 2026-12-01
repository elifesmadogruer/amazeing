"""Draw the maze in the terminal and run the interactive menu.

The maze is drawn on a grid of "pixels" twice as big as the maze:
cell (x, y) sits on pixel (2x + 1, 2y + 1) and the pixels between two
cells are the walls. Walls are drawn as thin lines with rounded
corners, and the "42" cells are filled so the digits are easy to read.
Every pixel is printed as two characters.
"""

from maze_output import write_maze
from mazegen.generator import EAST, SOUTH, MazeGenerator

RESET = "\033[0m"
CLEAR_SCREEN = "\033[H\033[2J"

ENTRY_COLOUR = "\033[92m"
EXIT_COLOUR = "\033[91m"
PATH_COLOUR = "\033[96m"
WALL_COLOURS: tuple[str, ...] = (
    "\033[37m",
    "\033[94m",
    "\033[32m",
    "\033[35m",
)
PATTERN_COLOURS: tuple[str, ...] = (
    "\033[93m",
    "\033[95m",
    "\033[97m",
)

# Kind of each pixel.
WALL = "#"
PATTERN = "4"
PATH = "."
ENTRY = "S"
EXIT = "E"
FLOOR = " "

# Line pieces, chosen by which neighbours are connected:
# up = 1, right = 2, down = 4, left = 8 (added together).
LINES = " ╵╶╰╷│╭├╴╯─┴╮┤┬┼"
NEIGHBOURS: tuple[tuple[int, int, int], ...] = (
    (1, 0, -1),
    (2, 1, 0),
    (4, 0, 1),
    (8, -1, 0),
)

STEPS: dict[str, tuple[int, int]] = {
    "N": (0, -1),
    "E": (1, 0),
    "S": (0, 1),
    "W": (-1, 0),
}

MENU = """=== A-Maze-ing ===
1. Re-generate a new maze
2. Show / Hide the shortest path
3. Rotate the wall colours
4. Rotate the "42" colours
5. Quit"""


def _build_pixels(generator: MazeGenerator, entry: tuple[int, int],
                  exit_cell: tuple[int, int], path: str) -> list[list[str]]:
    """Return the kind of every pixel (WALL, PATTERN, PATH, ...).

    Args:
        generator: The maze to draw.
        entry: Entry cell as (x, y).
        exit_cell: Exit cell as (x, y).
        path: Shortest path as N/E/S/W letters, or "" to hide it.

    Returns:
        The pixel grid, row by row.
    """
    grid = generator.get_grid()
    width, height = generator.width, generator.height
    pixels = [[WALL] * (2 * width + 1) for _ in range(2 * height + 1)]

    for y in range(height):
        for x in range(width):
            px, py = 2 * x + 1, 2 * y + 1
            blocked = generator.is_blocked(x, y)
            pixels[py][px] = PATTERN if blocked else FLOOR
            if not grid[y][x] & EAST:
                pixels[py][px + 1] = FLOOR
            elif blocked and x + 1 < width and generator.is_blocked(x + 1, y):
                pixels[py][px + 1] = PATTERN
            if not grid[y][x] & SOUTH:
                pixels[py + 1][px] = FLOOR
            elif blocked and y + 1 < height and generator.is_blocked(x, y + 1):
                pixels[py + 1][px] = PATTERN

    x, y = entry
    for letter in path:
        dx, dy = STEPS[letter]
        pixels[2 * y + 1 + dy][2 * x + 1 + dx] = PATH
        x, y = x + dx, y + dy
        pixels[2 * y + 1][2 * x + 1] = PATH

    pixels[2 * entry[1] + 1][2 * entry[0] + 1] = ENTRY
    pixels[2 * exit_cell[1] + 1][2 * exit_cell[0] + 1] = EXIT
    return pixels


def _line_piece(pixels: list[list[str]], px: int, py: int,
                kinds: str) -> str:
    """Return the two characters of a line pixel.

    Args:
        pixels: The pixel grid.
        px: Pixel column.
        py: Pixel row.
        kinds: Pixel kinds this line connects to.

    Returns:
        A line piece followed by "─" if the line goes on to the right.
    """
    index = 0
    for bit, dx, dy in NEIGHBOURS:
        nx, ny = px + dx, py + dy
        if (0 <= ny < len(pixels) and 0 <= nx < len(pixels[0])
                and pixels[ny][nx] in kinds):
            index += bit
    return LINES[index] + ("─" if index & 2 else " ")


def render(generator: MazeGenerator, entry: tuple[int, int],
           exit_cell: tuple[int, int], path: str,
           wall: str, pattern: str) -> str:
    """Build the coloured picture of the maze.

    Args:
        generator: The maze to draw.
        entry: Entry cell as (x, y).
        exit_cell: Exit cell as (x, y).
        path: Shortest path as N/E/S/W letters, or "" to hide it.
        wall: ANSI colour of the walls.
        pattern: ANSI colour of the "42" cells.

    Returns:
        The whole picture as one string, ready to print.
    """
    pixels = _build_pixels(generator, entry, exit_cell, path)
    lines = []
    for py, row in enumerate(pixels):
        text = ""
        for px, kind in enumerate(row):
            if kind == WALL:
                text += wall + _line_piece(pixels, px, py, WALL)
            elif kind == PATH:
                text += PATH_COLOUR + _line_piece(pixels, px, py,
                                                  PATH + ENTRY + EXIT)
            elif kind == PATTERN:
                text += pattern + "██"
            elif kind == ENTRY:
                text += ENTRY_COLOUR + "██"
            elif kind == EXIT:
                text += EXIT_COLOUR + "██"
            else:
                text += "  "
        lines.append(text + RESET)
    return "\n".join(lines)


def run_menu(generator: MazeGenerator, entry: tuple[int, int],
             exit_cell: tuple[int, int], perfect: bool,
             output_file: str) -> None:
    """Show the maze and answer the user until they quit.

    Invalid choices only print a message, and Ctrl+C / Ctrl+D quit
    cleanly, so the menu never crashes.

    Args:
        generator: A maze that is already generated.
        entry: Entry cell as (x, y).
        exit_cell: Exit cell as (x, y).
        perfect: Mode used when a new maze is generated.
        output_file: File rewritten each time a new maze is generated,
            so it always matches the maze on screen.
    """
    path = generator.shortest_path(entry, exit_cell)
    show_path = False
    wall_index = 0
    pattern_index = 0
    message = ""

    while True:
        print(CLEAR_SCREEN, end="")
        print(render(generator, entry, exit_cell,
                     path if show_path else "",
                     WALL_COLOURS[wall_index],
                     PATTERN_COLOURS[pattern_index]))
        print(MENU)
        if message:
            print(message)
        try:
            choice = input("Choice? (1-5): ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return

        message = ""
        if choice == "1":
            generator.generate(perfect, *entry)
            path = generator.shortest_path(entry, exit_cell)
            try:
                write_maze(output_file, generator, entry, exit_cell, path)
            except OSError as err:
                message = f"Could not update {output_file}: {err}"
        elif choice == "2":
            show_path = not show_path
        elif choice == "3":
            wall_index = (wall_index + 1) % len(WALL_COLOURS)
        elif choice == "4":
            pattern_index = (pattern_index + 1) % len(PATTERN_COLOURS)
        elif choice == "5":
            return
        else:
            message = f"'{choice}' is not a valid choice, enter 1 to 5."
