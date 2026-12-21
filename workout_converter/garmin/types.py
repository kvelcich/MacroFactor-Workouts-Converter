from dataclasses import dataclass
from typing import NamedTuple, TypedDict

from garmin_fit_sdk import Profile


@dataclass(frozen=True)
class GarminWorkout:
    category: str
    subtype: str


class _RequiredSetFields(TypedDict):
    category: list[str]
    category_subtype: list[int]
    repetitions: int
    set_type: str
    message_index: int


class GarminSet(_RequiredSetFields, total=False):
    weight: float
    weight_display_unit: str


class _GarminWorkouts(NamedTuple):
    SEATED_CABLE_ROW: GarminWorkout
    DUMBBELL_BICEPS_CURL: GarminWorkout
    PUSH_UP: GarminWorkout
    AIR_SQUAT: GarminWorkout
    BARBELL_BENCH_PRESS: GarminWorkout
    LAT_PULLDOWN: GarminWorkout


GARMIN_WORKOUTS = _GarminWorkouts(
    SEATED_CABLE_ROW=GarminWorkout("row", "seated_cable_row"),
    DUMBBELL_BICEPS_CURL=GarminWorkout("curl", "dumbbell_biceps_curl"),
    PUSH_UP=GarminWorkout("push_up", "push_up"),
    AIR_SQUAT=GarminWorkout("squat", "air_squat"),
    BARBELL_BENCH_PRESS=GarminWorkout("bench_press", "barbell_bench_press"),
    LAT_PULLDOWN=GarminWorkout("pull_up", "lat_pulldown"),
)


def _profile_number(type_name: str, name: str) -> int:
    values = Profile["types"].get(type_name, {})
    for number, profile_name in values.items():
        if profile_name == name:
            return number
    raise ValueError(f"Invalid Garmin {type_name} value: {name}")


def resolve_subtype(exercise: GarminWorkout) -> int:
    _profile_number("exercise_category", exercise.category)
    return _profile_number(f"{exercise.category}_exercise_name", exercise.subtype)


def _validate_exercises() -> None:
    for exercise in GARMIN_WORKOUTS:
        resolve_subtype(exercise)


_validate_exercises()
