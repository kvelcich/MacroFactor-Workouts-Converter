from pathlib import Path

from garmin_fit_sdk import CrcCalculator, Encoder, Profile

from workout_converter.garmin.fit_protocol import ByteOrder, Header, RecordHeader
from workout_converter.garmin.fit_stream import FITStream
from workout_converter.garmin.types import FITRecord, GarminSet

_SET_MESSAGE_NUMBER = Profile["mesg_num"]["SET"]


class FITFile:
    def __init__(self, data: bytes) -> None:
        self._data = data
        self._records = FITStream(data).scan()

    @classmethod
    def from_path(cls, path: Path) -> "FITFile":
        return cls(path.read_bytes())

    def __bytes__(self) -> bytes:
        return self._data

    def write(self, path: Path) -> None:
        path.write_bytes(bytes(self))

    def replace_sets(self, set_messages: list[GarminSet]) -> "FITFile":
        set_definition = self._get_set_definition()
        encoded_sets = [
            self._encode_set(message, set_definition.local_number)
            for message in set_messages
        ]
        body = self._body_with_sets(b"".join(encoded_sets))
        return FITFile(self._rebuild(body))

    @staticmethod
    def _encode_set(message: GarminSet, local_number: int) -> bytes:
        encoder = Encoder()
        encoder.on_mesg(_SET_MESSAGE_NUMBER, message)
        encoded = encoder.close()
        records = FITStream(encoded).scan()
        header_size = encoded[Header.SIZE_INDEX]
        data_size = int.from_bytes(
            encoded[Header.DATA_SIZE_SLICE], ByteOrder.LITTLE.value
        )
        body = bytearray(encoded[header_size : header_size + data_size])
        for record in records:
            raw = bytearray(record.raw)
            raw[0] = (raw[0] & ~RecordHeader.LOCAL_NUMBER_MASK) | local_number
            start = record.start - header_size
            body[start : start + len(raw)] = raw
        return bytes(body)

    def _get_set_definition(self) -> FITRecord:
        for record in self._records:
            if record.is_definition and record.global_number == _SET_MESSAGE_NUMBER:
                return record
        raise ValueError("FIT file has no set definition to replace")

    def _body_with_sets(self, encoded_sets: bytes) -> bytes:
        parts: list[bytes] = []
        replacement_inserted = False
        for record in self._records:
            if record.global_number == _SET_MESSAGE_NUMBER:
                if not replacement_inserted:
                    parts.append(encoded_sets)
                    replacement_inserted = True
                continue
            parts.append(record.raw)
        return b"".join(parts)

    def _rebuild(self, body: bytes) -> bytes:
        header_size = self._data[Header.SIZE_INDEX]
        header = bytearray(self._data[:header_size])
        header[Header.DATA_SIZE_SLICE] = len(body).to_bytes(
            Header.DATA_SIZE_LENGTH, ByteOrder.LITTLE.value
        )
        if header_size == Header.WITH_CRC_SIZE:
            self._write_header_crc(header)
        file_without_crc = bytes(header) + body
        file_crc = CrcCalculator.calculate_crc(
            file_without_crc, 0, len(file_without_crc)
        )
        file_crc_bytes = file_crc.to_bytes(Header.CRC_SIZE, ByteOrder.LITTLE.value)
        return file_without_crc + file_crc_bytes

    @staticmethod
    def _write_header_crc(header: bytearray) -> None:
        header[Header.CRC_SLICE] = bytes(Header.CRC_SIZE)
        header_crc = CrcCalculator.calculate_crc(header, 0, Header.CRC_SLICE.start)
        header[Header.CRC_SLICE] = header_crc.to_bytes(
            Header.CRC_SIZE, ByteOrder.LITTLE.value
        )
