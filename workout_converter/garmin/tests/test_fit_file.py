from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from garmin_fit_sdk import CrcCalculator, Decoder, Encoder, Profile, Stream

from workout_converter.garmin.fit_file import FITFile
from workout_converter.garmin.fit_stream import FITStream

START = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
NO_SET_PATH = Path(__file__).parents[2] / "tests" / "fixtures" / "activity.fit"


def _with_12_byte_header(data: bytes) -> bytes:
    raw = bytearray(data)
    assert raw[0] == 14
    del raw[12:14]
    raw[0] = 12
    crc = CrcCalculator.calculate_crc(raw, 0, len(raw) - 2)
    raw[-2:] = crc.to_bytes(2, "little")
    return bytes(raw)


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


def _new_sets() -> list[dict]:
    return [
        {
            "category": ["row"],
            "category_subtype": [18],
            "repetitions": 8,
            "set_type": "active",
            "message_index": 0,
            "duration": 3.0,
            "start_time": START,
            "timestamp": START + timedelta(seconds=3),
        },
        {
            "set_type": "rest",
            "message_index": 1,
            "duration": 2.0,
            "start_time": START + timedelta(seconds=3),
            "timestamp": START + timedelta(seconds=5),
        },
        {
            "category": ["push_up"],
            "category_subtype": [77],
            "repetitions": 14,
            "set_type": "active",
            "message_index": 2,
            "duration": 1.0,
            "start_time": START + timedelta(seconds=5),
            "timestamp": START + timedelta(seconds=6),
        },
    ]


def _non_set_records(data: bytes) -> list[tuple]:
    set_number = Profile["mesg_num"]["SET"]
    return [
        (record.global_number, record.local_number, record.is_definition, record.raw)
        for record in FITStream(data).scan()
        if record.global_number != set_number
    ]


def test_replace_sets_preserves_non_set_bytes_and_integrity() -> None:
    source = _source_fit()

    merged = bytes(FITFile(source).replace_sets(_new_sets()))

    assert Decoder(Stream.from_byte_array(merged)).check_integrity()
    assert _non_set_records(merged) == _non_set_records(source)


def test_replace_sets_decodes_new_timeline() -> None:
    merged = bytes(FITFile(_source_fit()).replace_sets(_new_sets()))

    messages, errors = Decoder(Stream.from_byte_array(merged)).read()

    assert errors == []
    sets = messages["set_mesgs"]
    assert [message["set_type"] for message in sets] == ["active", "rest", "active"]
    assert [message["message_index"] for message in sets] == [0, 1, 2]
    assert [message["duration"] for message in sets] == [3.0, 2.0, 1.0]
    assert sets[0]["repetitions"] == 8
    assert "repetitions" not in sets[1]
    assert sets[2]["repetitions"] == 14
    assert [message["heart_rate"] for message in messages["record_mesgs"]] == [80, 81]


def test_replace_sets_preserves_12_byte_header() -> None:
    source = _with_12_byte_header(_source_fit())
    assert Decoder(Stream.from_byte_array(source)).check_integrity()

    merged = bytes(FITFile(source).replace_sets(_new_sets()))

    assert merged[0] == 12
    assert Decoder(Stream.from_byte_array(merged)).check_integrity()
    messages, errors = Decoder(Stream.from_byte_array(merged)).read()
    assert errors == []
    assert [message["set_type"] for message in messages["set_mesgs"]] == [
        "active",
        "rest",
        "active",
    ]


def test_replace_sets_requires_existing_definition() -> None:
    with pytest.raises(ValueError, match="no set definition to replace"):
        FITFile(NO_SET_PATH.read_bytes()).replace_sets(_new_sets())


def test_fit_file_replacement_preserves_original_document() -> None:
    source = _source_fit()
    original = FITFile(source)

    merged = original.replace_sets(_new_sets())

    assert bytes(original) == source
    assert bytes(merged) != source
    assert Decoder(Stream.from_byte_array(bytes(merged))).check_integrity()


def test_fit_file_reads_path(tmp_path: Path) -> None:
    path = tmp_path / "activity.fit"
    path.write_bytes(_source_fit())

    assert bytes(FITFile.from_path(path)) == path.read_bytes()
