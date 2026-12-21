from datetime import date
from pathlib import Path

import pytest

from workout_converter.conversion_types import ExerciseSet, Workout
from workout_converter.macrofactor.parser import read_workout

EXPORT_PATH = Path(__file__).parents[2] / "tests" / "fixtures" / "macrofactor.xlsx"


def test_read_workout_reads_real_export_layout() -> None:
    workout = read_workout(EXPORT_PATH, date(2026, 12, 15))

    assert workout == Workout(
        name="Pull A",
        duration_s=1800,
        sets=[
            ExerciseSet(exercise="Cable Row", weight_lb=30.0, reps=8),
            ExerciseSet(exercise="Cable Row", weight_lb=40.0, reps=9),
            ExerciseSet(exercise="Single Arm Curl", weight_lb=5.0, reps=12),
            ExerciseSet(exercise="Single Arm Curl", weight_lb=6.0, reps=11),
            ExerciseSet(exercise="Single Arm Curl", weight_lb=8.0, reps=9),
            ExerciseSet(exercise="Push-Up", weight_lb=None, reps=14),
        ],
    )


def test_read_workout_rejects_missing_date() -> None:
    with pytest.raises(ValueError, match="No workout found for 2026-12-19"):
        read_workout(EXPORT_PATH, date(2026, 12, 19))


def test_read_workout_rejects_multiple_workouts_on_one_date() -> None:
    with pytest.raises(ValueError, match="Multiple workouts found for 2026-12-17"):
        read_workout(EXPORT_PATH, date(2026, 12, 17))
