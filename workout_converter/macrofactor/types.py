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
    WIDE_GRIP_LAT_PULLDOWN: MacroFactorExercise
    CABLE_ROPE_HIGH_ROW: MacroFactorExercise
    SINGLE_ARM_CABLE_REAR_DELT_FLY: MacroFactorExercise
    SINGLE_ARM_CABLE_CHEST_PRESS: MacroFactorExercise
    SINGLE_ARM_HIGH_CABLE_LATERAL_RAISE: MacroFactorExercise
    UNDERHAND_GRIP_CABLE_ROW: MacroFactorExercise
    SINGLE_ARM_HORIZONTAL_CABLE_FLY: MacroFactorExercise
    SINGLE_ARM_BAYESIAN_CURL: MacroFactorExercise


MACROFACTOR_EXERCISES = MacroFactorExercises(
    CABLE_ROW=MacroFactorExercise("Cable Row"),
    SINGLE_ARM_CURL=MacroFactorExercise("Single Arm Curl"),
    PUSH_UP=MacroFactorExercise("Push-Up"),
    BODYWEIGHT_SQUAT=MacroFactorExercise("Bodyweight Squat"),
    BENCH_PRESS=MacroFactorExercise("Bench Press"),
    LAT_PULLDOWN=MacroFactorExercise("Lat Pulldown"),
    WIDE_GRIP_LAT_PULLDOWN=MacroFactorExercise("Wide Grip Cable Lat Pulldown"),
    CABLE_ROPE_HIGH_ROW=MacroFactorExercise("Cable Rope High Row"),
    SINGLE_ARM_CABLE_REAR_DELT_FLY=MacroFactorExercise(
        "Single Arm Cable Rear Delt Fly"
    ),
    SINGLE_ARM_CABLE_CHEST_PRESS=MacroFactorExercise("Single Arm Cable Chest Press"),
    SINGLE_ARM_HIGH_CABLE_LATERAL_RAISE=MacroFactorExercise(
        "Single Arm High Cable Lateral Raise"
    ),
    UNDERHAND_GRIP_CABLE_ROW=MacroFactorExercise("Underhand Grip Cable Row"),
    SINGLE_ARM_HORIZONTAL_CABLE_FLY=MacroFactorExercise(
        "Single Arm Horizontal Cable Fly"
    ),
    SINGLE_ARM_BAYESIAN_CURL=MacroFactorExercise("Single Arm Bayesian Curl"),
)
