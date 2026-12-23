from pathlib import Path

import pytest
from garmin_fit_sdk import Encoder, Profile

from workout_converter.garmin.fit_stream import FITStream

ACTIVITY_PATH = Path(__file__).parents[2] / "tests" / "fixtures" / "activity.fit"


def _fit_bytes(body: bytes) -> bytes:
    header = (
        bytes((12, 0x10))
        + (0).to_bytes(2, "little")
        + len(body).to_bytes(4, "little")
        + b".FIT"
    )
    return header + body + b"\x00\x00"


def test_fit_stream_preserves_every_data_byte() -> None:
    data = ACTIVITY_PATH.read_bytes()
    records = FITStream(data).scan()
    data_end = data[0] + int.from_bytes(data[4:8], "little")

    assert b"".join(record.raw for record in records) == data[data[0] : data_end]
    assert all(record.raw == data[record.start : record.end] for record in records)
    data_numbers = {
        record.global_number for record in records if not record.is_definition
    }
    assert Profile["mesg_num"]["FILE_ID"] in data_numbers
    assert Profile["mesg_num"]["SESSION"] in data_numbers
    assert Profile["mesg_num"]["ACTIVITY"] in data_numbers


def test_fit_stream_identifies_set_messages() -> None:
    encoder = Encoder()
    encoder.on_mesg(Profile["mesg_num"]["FILE_ID"], {"type": "activity"})
    encoder.on_mesg(
        Profile["mesg_num"]["SET"],
        {"set_type": "active", "message_index": 0, "repetitions": 5},
    )

    records = FITStream(encoder.close()).scan()
    data_numbers = [
        record.global_number for record in records if not record.is_definition
    ]
    assert data_numbers == [Profile["mesg_num"]["FILE_ID"], Profile["mesg_num"]["SET"]]


def test_fit_stream_accounts_for_developer_fields() -> None:
    definition = bytes.fromhex("60 00 00 14 00 01 fd 04 86 01 07 02 00")
    data_record = b"\x00" + b"\x01\x02\x03\x04\x05\x06"
    data = _fit_bytes(definition + data_record)

    records = FITStream(data).scan()

    assert len(records) == 2
    assert records[0].is_definition
    assert not records[1].is_definition
    assert records[0].global_number == Profile["mesg_num"]["RECORD"]
    assert records[1].raw == data_record


@pytest.mark.parametrize(
    ("data", "error"),
    [
        (b"not a FIT file", "Invalid FIT header"),
        (_fit_bytes(b"\x00"), "Data record has no message definition"),
        (_fit_bytes(b"\x40\x00\x00"), "Truncated FIT message definition"),
    ],
)
def test_fit_stream_rejects_malformed_data(data: bytes, error: str) -> None:
    with pytest.raises(ValueError, match=error):
        FITStream(data).scan()


def test_fit_stream_rejects_truncated_file() -> None:
    with pytest.raises(ValueError, match="data size does not match file length"):
        FITStream(ACTIVITY_PATH.read_bytes()[:-1]).scan()
