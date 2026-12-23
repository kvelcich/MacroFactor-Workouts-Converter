from pathlib import Path

from workout_converter.conversion_types import Workout
from workout_converter.garmin.activity import read_activity_date, read_activity_timing
from workout_converter.garmin.fit_file import FITFile
from workout_converter.garmin.set_builder import build_set_timeline
from workout_converter.macrofactor.parser import read_workout


def _find_workout(macrofactor_xlsx: Path, garmin_fit: Path) -> Workout:
    return read_workout(macrofactor_xlsx, read_activity_date(garmin_fit))


def convert(macrofactor_xlsx: Path, garmin_fit: Path) -> bytes:
    activity_timing = read_activity_timing(garmin_fit)
    workout = read_workout(macrofactor_xlsx, activity_timing.local_date)
    set_timeline = build_set_timeline(workout, activity_timing.start_time)
    converted_fit_file = FITFile.from_path(garmin_fit).replace_sets(set_timeline)
    return bytes(converted_fit_file)
