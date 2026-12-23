from datetime import datetime, timedelta, timezone
from pathlib import Path

from garmin_fit_sdk import Decoder, Encoder, Profile, Stream

from workout_converter.api import _find_workout, convert
from workout_converter.conversion_types import ExerciseSet, Workout

FIXTURES = Path(__file__).parent / "fixtures"
START = datetime(2026, 12, 18, 12, tzinfo=timezone.utc)


def _source_fit() -> bytes:
    encoder = Encoder()
    encoder.on_mesg(Profile["mesg_num"]["FILE_ID"], {"type": "activity"})
    encoder.on_mesg(
        Profile["mesg_num"]["RECORD"],
        {"timestamp": START, "heart_rate": 80},
    )
    encoder.on_mesg(
        Profile["mesg_num"]["SET"],
        {"set_type": "active", "message_index": 0, "repetitions": 1},
    )
    encoder.on_mesg(
        Profile["mesg_num"]["RECORD"],
        {"timestamp": START + timedelta(seconds=1), "heart_rate": 81},
    )
    encoder.on_mesg(
        Profile["mesg_num"]["SESSION"],
        {
            "timestamp": START,
            "start_time": START,
            "total_elapsed_time": 60.0,
            "total_timer_time": 60.0,
        },
    )
    encoder.on_mesg(
        Profile["mesg_num"]["ACTIVITY"],
        {
            "timestamp": START,
            "local_timestamp": START,
            "total_timer_time": 60.0,
            "num_sessions": 1,
        },
    )
    return encoder.close()


def test_find_workout_matches_garmin_local_date() -> None:
    workout = _find_workout(FIXTURES / "macrofactor.xlsx", FIXTURES / "activity.fit")

    assert workout == Workout(
        name="Pull B",
        duration_s=1500,
        sets=[
            ExerciseSet(exercise="Lat Pulldown", weight_lb=42.0, reps=7),
            ExerciseSet(exercise="Cable Row", weight_lb=36.0, reps=11),
        ],
    )


def test_convert_returns_merged_fit_bytes(tmp_path: Path) -> None:
    source = _source_fit()
    fit_path = tmp_path / "activity.fit"
    fit_path.write_bytes(source)

    result = convert(FIXTURES / "macrofactor.xlsx", fit_path)

    assert fit_path.read_bytes() == source
    assert list(tmp_path.iterdir()) == [fit_path]
    assert Decoder(Stream.from_byte_array(result)).check_integrity()
    messages, errors = Decoder(Stream.from_byte_array(result)).read()
    assert errors == []
    sets = messages["set_mesgs"]
    assert [message["set_type"] for message in sets] == [
        "active",
        "rest",
        "active",
    ]
    assert [message["message_index"] for message in sets] == [0, 1, 2]
    assert [message["duration"] for message in sets] == [500.0, 500.0, 500.0]
    assert sets[0]["repetitions"] == 7
    assert sets[2]["repetitions"] == 11
    assert "repetitions" not in sets[1]
    records = messages["record_mesgs"]
    assert [message["heart_rate"] for message in records] == [80, 81]
    assert records[0]["timestamp"] == START
