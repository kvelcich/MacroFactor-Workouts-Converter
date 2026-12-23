from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from garmin_fit_sdk import Encoder, Profile

from workout_converter.garmin.activity import (
    ActivityTiming,
    _date_from_messages,
    read_activity_date,
    read_activity_timing,
)

FIT_PATH = Path(__file__).parents[2] / "tests" / "fixtures" / "activity.fit"


def _write_activity_fit(path: Path, include_records: bool = True) -> Path:
    start = datetime(2026, 12, 19, 4, 9, 31, tzinfo=timezone.utc)
    encoder = Encoder()
    if include_records:
        encoder.on_mesg(
            Profile["mesg_num"]["RECORD"],
            {"timestamp": datetime(2026, 12, 19, 4, 0, tzinfo=timezone.utc)},
        )
        encoder.on_mesg(
            Profile["mesg_num"]["RECORD"],
            {"timestamp": start},
        )
    encoder.on_mesg(Profile["mesg_num"]["SESSION"], {"start_time": start})
    encoder.on_mesg(
        Profile["mesg_num"]["ACTIVITY"],
        {"timestamp": start, "local_timestamp": start, "num_sessions": 1},
    )
    path.write_bytes(encoder.close())
    return path


def test_read_activity_timing_returns_local_date_and_first_record(
    tmp_path: Path,
) -> None:
    path = _write_activity_fit(tmp_path / "activity.fit")

    assert read_activity_timing(path) == ActivityTiming(
        local_date=date(2026, 12, 19),
        start_time=datetime(2026, 12, 19, 4, 0, tzinfo=timezone.utc),
    )


def test_read_activity_timing_requires_recorded_timestamps(tmp_path: Path) -> None:
    path = _write_activity_fit(tmp_path / "activity.fit", include_records=False)

    with pytest.raises(ValueError, match="no timestamped record messages"):
        read_activity_timing(path)


def test_read_activity_date_uses_local_date() -> None:
    assert read_activity_date(FIT_PATH) == date(2026, 12, 18)


def test_date_from_messages_uses_earliest_session_start() -> None:
    messages = {
        "activity_mesgs": [
            {"timestamp": 1166587771, "local_timestamp": 1166558971},
        ],
        "session_mesgs": [
            {"start_time": 1166587771},
            {"start_time": 1166587771 - 86400},
        ],
    }

    assert _date_from_messages(messages) == date(2026, 12, 17)


@pytest.mark.parametrize(
    ("messages", "error"),
    [
        ({}, "exactly one activity message"),
        ({"activity_mesgs": [{}, {}]}, "exactly one activity message"),
        ({"activity_mesgs": [{}]}, "no session messages"),
        (
            {"activity_mesgs": [{}], "session_mesgs": [{"start_time": 1}]},
            "missing timestamp field: timestamp",
        ),
        (
            {
                "activity_mesgs": [{"timestamp": 1}],
                "session_mesgs": [{"start_time": 1}],
            },
            "missing timestamp field: local_timestamp",
        ),
        (
            {
                "activity_mesgs": [{"timestamp": 1, "local_timestamp": 1}],
                "session_mesgs": [{}],
            },
            "missing timestamp field: start_time",
        ),
    ],
)
def test_date_from_messages_rejects_missing_metadata(
    messages: dict, error: str
) -> None:
    with pytest.raises(ValueError, match=error):
        _date_from_messages(messages)


def test_read_activity_date_rejects_invalid_fit(tmp_path: Path) -> None:
    path = tmp_path / "invalid.fit"
    path.write_text("not a FIT file")

    with pytest.raises(ValueError, match="Could not decode FIT file"):
        read_activity_date(path)
