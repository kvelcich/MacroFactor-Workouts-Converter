from datetime import datetime, timedelta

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


def _slot_durations(set_count: int, duration_s: int) -> list[int]:
    if set_count == 0:
        return []
    slot_count = 2 * set_count - 1
    if duration_s < slot_count:
        raise ValueError("Workout duration is too short for active/rest slots")
    base, remainder = divmod(duration_s, slot_count)
    return [base + 1] * remainder + [base] * (slot_count - remainder)


def build_set_timeline(workout: Workout, start_time: datetime) -> list[GarminSet]:
    active_set_messages = build_set_messages(workout)
    durations = _slot_durations(len(active_set_messages), workout.duration_s)
    timeline: list[GarminSet] = []
    for index, message in enumerate(active_set_messages):
        timeline.append(message)
        if index < len(active_set_messages) - 1:
            timeline.append(GarminSet(set_type="rest", message_index=len(timeline)))

    current = start_time
    for index, message in enumerate(timeline):
        duration = durations[index]
        message["start_time"] = current
        current += timedelta(seconds=duration)
        message["timestamp"] = current
        message["duration"] = duration
        message["message_index"] = index
    return timeline
