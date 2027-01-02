from dataclasses import dataclass
from datetime import datetime
from typing import NamedTuple, TypedDict

from garmin_fit_sdk import Profile


@dataclass(frozen=True)
class GarminExercise:
    category: str
    subtype: str


class _RequiredSetFields(TypedDict):
    set_type: str
    message_index: int


class GarminSet(_RequiredSetFields, total=False):
    category: list[str]
    category_subtype: list[int]
    repetitions: int
    weight: float
    weight_display_unit: str
    duration: float
    start_time: datetime
    timestamp: datetime


@dataclass(frozen=True)
class FITRecord:
    """A FIT record with zero-based, end-exclusive byte offsets into the source data."""

    start: int  # Zero-based byte offset where the record starts.
    end: int  # Exclusive byte offset where the record ends.
    global_number: int  # FIT global message number.
    local_number: int  # Local ID referencing this message's field definition.
    is_definition: bool  # True for definition records; false for data records.
    raw: bytes  # Exact original bytes for this record.


class _GarminExercises(NamedTuple):
    SEATED_CABLE_ROW: GarminExercise
    DUMBBELL_BICEPS_CURL: GarminExercise
    PUSH_UP: GarminExercise
    AIR_SQUAT: GarminExercise
    BARBELL_BENCH_PRESS: GarminExercise
    LAT_PULLDOWN: GarminExercise
    WIDE_GRIP_LAT_PULLDOWN: GarminExercise
    ROPE_HANDLE_CABLE_ROW: GarminExercise
    SINGLE_ARM_CABLE_REVERSE_FLYE: GarminExercise
    SINGLE_ARM_CABLE_CHEST_PRESS: GarminExercise
    ONE_ARM_CABLE_LATERAL_RAISE: GarminExercise
    UNDERHAND_GRIP_CABLE_ROW: GarminExercise
    CABLE_CROSSOVER: GarminExercise
    BEHIND_THE_BACK_ONE_ARM_CABLE_CURL: GarminExercise


GARMIN_EXERCISES = _GarminExercises(
    SEATED_CABLE_ROW=GarminExercise("row", "seated_cable_row"),
    DUMBBELL_BICEPS_CURL=GarminExercise("curl", "dumbbell_biceps_curl"),
    PUSH_UP=GarminExercise("push_up", "push_up"),
    AIR_SQUAT=GarminExercise("squat", "air_squat"),
    BARBELL_BENCH_PRESS=GarminExercise("bench_press", "barbell_bench_press"),
    LAT_PULLDOWN=GarminExercise("pull_up", "lat_pulldown"),
    WIDE_GRIP_LAT_PULLDOWN=GarminExercise("pull_up", "wide_grip_lat_pulldown"),
    ROPE_HANDLE_CABLE_ROW=GarminExercise("row", "rope_handle_cable_row"),
    SINGLE_ARM_CABLE_REVERSE_FLYE=GarminExercise(
        "flye", "single_arm_standing_cable_reverse_flye"
    ),
    SINGLE_ARM_CABLE_CHEST_PRESS=GarminExercise(
        "bench_press", "single_arm_cable_chest_press"
    ),
    ONE_ARM_CABLE_LATERAL_RAISE=GarminExercise(
        "lateral_raise", "one_arm_cable_lateral_raise"
    ),
    UNDERHAND_GRIP_CABLE_ROW=GarminExercise("row", "underhand_grip_cable_row"),
    CABLE_CROSSOVER=GarminExercise("flye", "cable_crossover"),
    BEHIND_THE_BACK_ONE_ARM_CABLE_CURL=GarminExercise(
        "curl", "behind_the_back_one_arm_cable_curl"
    ),
)


def _profile_number(type_name: str, name: str) -> int:
    values = Profile["types"].get(type_name, {})
    for number, profile_name in values.items():
        if profile_name == name:
            return number
    raise ValueError(f"Invalid Garmin {type_name} value: {name}")


def resolve_subtype(exercise: GarminExercise) -> int:
    _profile_number("exercise_category", exercise.category)
    return _profile_number(f"{exercise.category}_exercise_name", exercise.subtype)


def _validate_exercises() -> None:
    for exercise in GARMIN_EXERCISES:
        resolve_subtype(exercise)


_validate_exercises()
