from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from garmin_fit_sdk import FIT_EPOCH_S, Decoder, Stream


@dataclass(frozen=True)
class ActivityTiming:
    local_date: date
    start_time: datetime


def _timing_from_messages(messages: dict) -> ActivityTiming:
    activities = messages.get("activity_mesgs", [])
    if len(activities) != 1:
        raise ValueError("FIT file must contain exactly one activity message")
    activity = activities[0]

    sessions = messages.get("session_mesgs", [])
    if not sessions:
        raise ValueError("FIT file contains no session messages")
    try:
        timestamp = activity["timestamp"]
        local_timestamp = activity["local_timestamp"]
        start_timestamp = min(session["start_time"] for session in sessions)
    except KeyError as error:
        raise ValueError(
            f"FIT file is missing timestamp field: {error.args[0]}"
        ) from error

    timezone_offset = local_timestamp - timestamp
    start_time = datetime.fromtimestamp(start_timestamp + FIT_EPOCH_S, timezone.utc)
    local_date = (start_time + timedelta(seconds=timezone_offset)).date()
    return ActivityTiming(local_date=local_date, start_time=start_time)


def _read_messages(fit_path: Path) -> dict:
    messages, errors = Decoder(Stream.from_file(str(fit_path))).read(
        convert_datetimes_to_dates=False,
        merge_heart_rates=False,
    )
    if errors:
        raise ValueError(f"Could not decode FIT file: {errors[0]}") from errors[0]
    return messages


def read_activity_date(fit_path: Path) -> date:
    return read_activity_timing(fit_path).local_date


def read_activity_timing(fit_path: Path) -> ActivityTiming:
    return _timing_from_messages(_read_messages(fit_path))
