import argparse
from collections.abc import Sequence
from pathlib import Path

from workout_converter.api import convert

CONVERTED_SUFFIX = "_converted.fit"


def _output_file(output: Path, garmin_fit: Path) -> Path:
    if output.is_dir():
        return output / f"{garmin_fit.stem}{CONVERTED_SUFFIX}"
    return output


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Convert a MacroFactor Workouts export using a Garmin FIT file."
    )
    parser.add_argument(
        "macrofactor_xlsx", type=Path, help="MacroFactor Workouts XLSX export"
    )
    parser.add_argument("garmin_fit", type=Path, help="Garmin FIT file")
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Output FIT file or directory for <garmin-stem>_converted.fit",
    )
    args = parser.parse_args(argv)
    output_file = _output_file(args.output, args.garmin_fit)
    output_file.write_bytes(convert(args.macrofactor_xlsx, args.garmin_fit))


if __name__ == "__main__":
    main()
