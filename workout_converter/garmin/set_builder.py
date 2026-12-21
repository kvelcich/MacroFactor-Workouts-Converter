from workout_converter.conversion_types import Workout
from workout_converter.garmin.exercise_map import resolve_exercise
from workout_converter.garmin.types import GarminSet, resolve_subtype
from workout_converter.macrofactor.types import MacroFactorExercise

POUNDS_TO_KG = 0.45359237


def build_set_messages(workout: Workout) -> list[GarminSet]:
    messages: list[GarminSet] = []
    for index, exercise_set in enumerate(workout.sets):
        exercise = resolve_exercise(MacroFactorExercise(exercise_set.exercise))
        message = GarminSet(
            category=[exercise.category],
            category_subtype=[resolve_subtype(exercise)],
            repetitions=exercise_set.reps,
            set_type="active",
            message_index=index,
        )
        if exercise_set.weight_lb is not None:
            message["weight"] = exercise_set.weight_lb * POUNDS_TO_KG
            message["weight_display_unit"] = "pound"
        messages.append(message)
    return messages
