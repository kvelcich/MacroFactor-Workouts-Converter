from workout_converter.garmin.types import GARMIN_WORKOUTS, GarminWorkout
from workout_converter.macrofactor.types import (
    MACROFACTOR_EXERCISES,
    MacroFactorExercise,
)

EXERCISE_MAP: dict[MacroFactorExercise, GarminWorkout] = {
    MACROFACTOR_EXERCISES.CABLE_ROW: GARMIN_WORKOUTS.SEATED_CABLE_ROW,
    MACROFACTOR_EXERCISES.SINGLE_ARM_CURL: GARMIN_WORKOUTS.DUMBBELL_BICEPS_CURL,
    MACROFACTOR_EXERCISES.PUSH_UP: GARMIN_WORKOUTS.PUSH_UP,
    MACROFACTOR_EXERCISES.BODYWEIGHT_SQUAT: GARMIN_WORKOUTS.AIR_SQUAT,
    MACROFACTOR_EXERCISES.BENCH_PRESS: GARMIN_WORKOUTS.BARBELL_BENCH_PRESS,
    MACROFACTOR_EXERCISES.LAT_PULLDOWN: GARMIN_WORKOUTS.LAT_PULLDOWN,
}


def resolve_exercise(exercise: MacroFactorExercise) -> GarminWorkout:
    if exercise not in EXERCISE_MAP:
        raise ValueError(f"No Garmin exercise mapping for {exercise.name!r}")
    return EXERCISE_MAP[exercise]
