from datetime import datetime, timedelta, timezone

import pytest
from garmin_fit_sdk import Decoder, Encoder, Profile, Stream

from workout_converter.conversion_types import ExerciseSet, Workout
from workout_converter.garmin.exercise_map import EXERCISE_MAP
from workout_converter.garmin.set_builder import build_set_messages, build_set_timeline
from workout_converter.garmin.types import GarminExercise
from workout_converter.macrofactor.types import MacroFactorExercise


def _workout() -> Workout:
    return Workout(
        name="Pull",
        duration_s=15,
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
    workout = Workout(
        name="Test", duration_s=60, sets=[ExerciseSet("Unknown", None, 5)]
    )
    with pytest.raises(ValueError, match="No Garmin exercise mapping for 'Unknown'"):
        build_set_messages(workout)


def test_build_set_messages_rejects_invalid_mapping(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(
        EXERCISE_MAP,
        MacroFactorExercise("Bad Mapping"),
        GarminExercise("row", "not_a_row"),
    )
    workout = Workout(
        name="Test", duration_s=60, sets=[ExerciseSet("Bad Mapping", None, 5)]
    )
    with pytest.raises(ValueError, match="Invalid Garmin row_exercise_name value"):
        build_set_messages(workout)


@pytest.mark.parametrize("exercise", EXERCISE_MAP)
def test_exercise_mappings_resolve_against_profile(
    exercise: MacroFactorExercise,
) -> None:
    workout = Workout(
        name="Test", duration_s=60, sets=[ExerciseSet(exercise.name, None, 5)]
    )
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


def test_build_set_timeline() -> None:
    workout = _workout()
    workout.duration_s = 16
    start = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)

    timeline = build_set_timeline(workout, start)

    assert [message["set_type"] for message in timeline] == [
        "active",
        "rest",
        "active",
        "rest",
        "active",
    ]
    assert [message["message_index"] for message in timeline] == list(range(5))
    assert [message["duration"] for message in timeline] == [4, 3, 3, 3, 3]
    assert [message["start_time"] for message in timeline] == [
        start + timedelta(seconds=offset) for offset in (0, 4, 7, 10, 13)
    ]
    assert [message["timestamp"] for message in timeline] == [
        start + timedelta(seconds=offset) for offset in (4, 7, 10, 13, 16)
    ]
    assert timeline[0]["category"] == ["row"]
    assert timeline[2]["repetitions"] == 9
    assert timeline[4]["category"] == ["push_up"]
    for message in (timeline[1], timeline[3]):
        assert "category" not in message
        assert "repetitions" not in message
        assert "weight" not in message


def test_build_set_timeline_allows_empty_workout() -> None:
    workout = Workout(name="Empty", duration_s=0, sets=[])
    start = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
    assert build_set_timeline(workout, start) == []


def test_build_set_timeline_rejects_insufficient_duration() -> None:
    workout = _workout()
    workout.duration_s = 4
    start = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
    with pytest.raises(ValueError, match="too short for active/rest slots"):
        build_set_timeline(workout, start)


def test_set_timeline_encode_and_decode() -> None:
    start = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
    encoder = Encoder()
    for message in build_set_timeline(_workout(), start):
        encoder.on_mesg(Profile["mesg_num"]["SET"], message)
    messages, errors = Decoder(Stream.from_byte_array(encoder.close())).read()

    assert errors == []
    sets = messages["set_mesgs"]
    assert [message["set_type"] for message in sets] == [
        "active",
        "rest",
        "active",
        "rest",
        "active",
    ]
    assert [message["message_index"] for message in sets] == list(range(5))
    assert [message["duration"] for message in sets] == [3, 3, 3, 3, 3]
    assert sets[0]["start_time"] == start
    assert sets[0]["timestamp"] == start + timedelta(seconds=3)
    assert sets[-1]["timestamp"] == start + timedelta(seconds=15)
    assert "category" not in sets[1]
    assert "repetitions" not in sets[1]
