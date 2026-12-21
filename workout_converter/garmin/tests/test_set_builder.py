import pytest
from garmin_fit_sdk import Decoder, Encoder, Profile, Stream

from workout_converter.conversion_types import ExerciseSet, Workout
from workout_converter.garmin.exercise_map import EXERCISE_MAP
from workout_converter.garmin.set_builder import build_set_messages
from workout_converter.garmin.types import GarminExercise
from workout_converter.macrofactor.types import MacroFactorExercise


def _workout() -> Workout:
    return Workout(
        name="Pull",
        sets=[
            ExerciseSet(exercise="Cable Row", weight_lb=30.0, reps=8),
            ExerciseSet(exercise="Cable Row", weight_lb=40.0, reps=9),
            ExerciseSet(exercise="Push-Up", weight_lb=None, reps=14),
        ],
    )


def test_build_set_messages() -> None:
    assert build_set_messages(_workout()) == [
        {
            "category": ["row"],
            "category_subtype": [18],
            "repetitions": 8,
            "set_type": "active",
            "message_index": 0,
            "weight": 30 * 0.45359237,
            "weight_display_unit": "pound",
        },
        {
            "category": ["row"],
            "category_subtype": [18],
            "repetitions": 9,
            "set_type": "active",
            "message_index": 1,
            "weight": 40 * 0.45359237,
            "weight_display_unit": "pound",
        },
        {
            "category": ["push_up"],
            "category_subtype": [77],
            "repetitions": 14,
            "set_type": "active",
            "message_index": 2,
        },
    ]


def test_build_set_messages_rejects_unknown_exercise() -> None:
    workout = Workout(name="Test", sets=[ExerciseSet("Unknown", None, 5)])
    with pytest.raises(ValueError, match="No Garmin exercise mapping for 'Unknown'"):
        build_set_messages(workout)


def test_build_set_messages_rejects_invalid_mapping(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(
        EXERCISE_MAP,
        MacroFactorExercise("Bad Mapping"),
        GarminExercise("row", "not_a_row"),
    )
    workout = Workout(name="Test", sets=[ExerciseSet("Bad Mapping", None, 5)])
    with pytest.raises(ValueError, match="Invalid Garmin row_exercise_name value"):
        build_set_messages(workout)


@pytest.mark.parametrize("exercise", EXERCISE_MAP)
def test_exercise_mappings_resolve_against_profile(exercise: MacroFactorExercise) -> None:
    workout = Workout(name="Test", sets=[ExerciseSet(exercise.name, None, 5)])
    assert build_set_messages(workout)[0]["category_subtype"][0] >= 0


def test_set_messages_encode_and_decode() -> None:
    encoder = Encoder()
    for message in build_set_messages(_workout()):
        encoder.on_mesg(Profile["mesg_num"]["SET"], message)
    messages, errors = Decoder(Stream.from_byte_array(encoder.close())).read()

    assert errors == []
    sets = messages["set_mesgs"]
    assert [message["repetitions"] for message in sets] == [8, 9, 14]
    assert [message["message_index"] for message in sets] == [0, 1, 2]
    assert sets[0]["category"] == "row"
    assert sets[0]["category_subtype"] == 18
    assert sets[0]["weight"] == 13.625
    assert sets[0]["weight_display_unit"] == "pound"
    assert "weight" not in sets[2]
    assert "weight_display_unit" not in sets[2]
