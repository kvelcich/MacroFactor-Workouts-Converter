from workout_converter.garmin.types import GARMIN_EXERCISES, GarminExercise
from workout_converter.macrofactor.types import (
    MACROFACTOR_EXERCISES,
    MacroFactorExercise,
)

EXERCISE_MAP: dict[MacroFactorExercise, GarminExercise] = {
    MACROFACTOR_EXERCISES.CABLE_ROW: GARMIN_EXERCISES.SEATED_CABLE_ROW,
    MACROFACTOR_EXERCISES.SINGLE_ARM_CURL: GARMIN_EXERCISES.DUMBBELL_BICEPS_CURL,
    MACROFACTOR_EXERCISES.PUSH_UP: GARMIN_EXERCISES.PUSH_UP,
    MACROFACTOR_EXERCISES.BODYWEIGHT_SQUAT: GARMIN_EXERCISES.AIR_SQUAT,
    MACROFACTOR_EXERCISES.BENCH_PRESS: GARMIN_EXERCISES.BARBELL_BENCH_PRESS,
    MACROFACTOR_EXERCISES.LAT_PULLDOWN: GARMIN_EXERCISES.LAT_PULLDOWN,
}


def resolve_exercise(exercise: MacroFactorExercise) -> GarminExercise:
    if exercise not in EXERCISE_MAP:
        raise ValueError(f"No Garmin exercise mapping for {exercise.name!r}")
    return EXERCISE_MAP[exercise]
