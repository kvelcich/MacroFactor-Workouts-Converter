import argparse
from collections.abc import Sequence
from pathlib import Path

from workout_converter.api import convert


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Convert a MacroFactor Workouts export using a Garmin FIT file."
    )
    parser.add_argument("macrofactor_xlsx", type=Path, help="MacroFactor Workouts XLSX export")
    parser.add_argument("garmin_fit", type=Path, help="Garmin FIT file")
    args = parser.parse_args(argv)
    convert(args.macrofactor_xlsx, args.garmin_fit)


if __name__ == "__main__":
    main()
