"""Write a generated maze to the output file."""

from mazegen.generator import MazeGenerator

Coord = tuple[int, int]


def write_maze(path: str, generator: MazeGenerator,
               entry: Coord, exit_cell: Coord, solution: str) -> None:
    """Write the maze in hexadecimal, then entry, exit and solution.

    Each cell is written as one hex digit (0-9, A-F) of its wall bitmask,
    one maze row per line. After an empty line come the entry, the exit
    and the shortest path. Every line ends with a newline.

    Args:
        path: Output file path.
        generator: A maze that has already been generated.
        entry: Entry cell as (x, y).
        exit_cell: Exit cell as (x, y).
        solution: Shortest path as N/E/S/W letters.

    Raises:
        OSError: If the file cannot be written.
    """
    with open(path, "w", encoding="utf-8") as out:
        for row in generator.get_grid():
            out.write("".join(f"{cell:X}" for cell in row) + "\n")
        out.write("\n")
        out.write(f"{entry[0]},{entry[1]}\n")
        out.write(f"{exit_cell[0]},{exit_cell[1]}\n")
        out.write(f"{solution}\n")
