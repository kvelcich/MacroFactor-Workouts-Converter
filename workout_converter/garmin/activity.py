from datetime import date, datetime, timezone
from pathlib import Path

from garmin_fit_sdk import FIT_EPOCH_S, Decoder, Stream


def _date_from_messages(messages: dict) -> date:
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
        start_time = min(session["start_time"] for session in sessions)
    except KeyError as error:
        raise ValueError(
            f"FIT file is missing timestamp field: {error.args[0]}"
        ) from error

    timezone_offset = local_timestamp - timestamp
    local_start = datetime.fromtimestamp(
        start_time + timezone_offset + FIT_EPOCH_S,
        timezone.utc,
    )
    return local_start.date()


def read_activity_date(fit_path: Path) -> date:
    messages, errors = Decoder(Stream.from_file(str(fit_path))).read(
        convert_datetimes_to_dates=False,
        merge_heart_rates=False,
    )
    if errors:
        raise ValueError(f"Could not decode FIT file: {errors[0]}") from errors[0]
    return _date_from_messages(messages)
