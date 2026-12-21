from pathlib import Path

import pytest

from workout_converter.api import _find_workout
from workout_converter.conversion_types import ExerciseSet, Workout

FIXTURES = Path(__file__).parent / "fixtures"


def test_find_workout_matches_garmin_local_date() -> None:
    workout = _find_workout(FIXTURES / "macrofactor.xlsx", FIXTURES / "activity.fit")

    assert workout == Workout(
        name="Pull B",
        duration_s=1500,
        sets=[
            ExerciseSet(exercise="Lat Pulldown", weight_lb=42.0, reps=7),
            ExerciseSet(exercise="Cable Row", weight_lb=36.0, reps=11),
        ],
    )


@pytest.mark.skip(reason="Conversion behavior is not defined yet")
def test_convert() -> None:
    pass
