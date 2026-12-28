import argparse
from collections.abc import Sequence
from pathlib import Path

from workout_converter.api import convert

CONVERTED_SUFFIX = "_converted.fit"


def _output_file(output: Path, garmin_fit: Path) -> Path:
    if output.is_dir() or (not output.exists() and not output.suffix):
        return output / f"{garmin_fit.stem}{CONVERTED_SUFFIX}"
    if output.suffix.lower() == ".fit":
        return output
    raise ValueError("--output must be a .fit file or directory")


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
    converted = convert(args.macrofactor_xlsx, args.garmin_fit)
    output_file = _output_file(args.output, args.garmin_fit)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_bytes(converted)


if __name__ == "__main__":
    main()
