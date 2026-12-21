from pathlib import Path

from workout_converter.conversion_types import Workout
from workout_converter.garmin.activity import read_activity_date
from workout_converter.macrofactor.parser import read_workout


def _find_workout(macrofactor_xlsx: Path, garmin_fit: Path) -> Workout:
    return read_workout(macrofactor_xlsx, read_activity_date(garmin_fit))


def convert(macrofactor_xlsx: Path, garmin_fit: Path) -> None:
    raise NotImplementedError("Workout conversion is not implemented yet")
