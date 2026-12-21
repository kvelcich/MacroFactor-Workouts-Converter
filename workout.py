from dataclasses import dataclass


@dataclass
class ExerciseSet:
    exercise: str
    weight_lb: float | None
    reps: int


@dataclass
class Workout:
    name: str
    sets: list[ExerciseSet]
