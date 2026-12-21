from dataclasses import dataclass
from typing import NamedTuple


@dataclass(frozen=True)
class MacroFactorExercise:
    name: str


class MacroFactorExercises(NamedTuple):
    CABLE_ROW: MacroFactorExercise
    SINGLE_ARM_CURL: MacroFactorExercise
    PUSH_UP: MacroFactorExercise
    BODYWEIGHT_SQUAT: MacroFactorExercise
    BENCH_PRESS: MacroFactorExercise
    LAT_PULLDOWN: MacroFactorExercise


MACROFACTOR_EXERCISES = MacroFactorExercises(
    CABLE_ROW=MacroFactorExercise("Cable Row"),
    SINGLE_ARM_CURL=MacroFactorExercise("Single Arm Curl"),
    PUSH_UP=MacroFactorExercise("Push-Up"),
    BODYWEIGHT_SQUAT=MacroFactorExercise("Bodyweight Squat"),
    BENCH_PRESS=MacroFactorExercise("Bench Press"),
    LAT_PULLDOWN=MacroFactorExercise("Lat Pulldown"),
)
