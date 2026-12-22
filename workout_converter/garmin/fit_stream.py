from dataclasses import dataclass
from enum import Enum, IntEnum

from workout_converter.garmin.types import FITRecord


class _Header:
    MIN_FILE_SIZE = 14
    SUPPORTED_SIZES = (12, 14)
    SIGNATURE = b".FIT"
    SIGNATURE_SLICE = slice(8, 12)
    DATA_SIZE_SLICE = slice(4, 8)
    CRC_SIZE = 2
    SIZE_INDEX = 0


class _RecordHeader:
    COMPRESSED_TIMESTAMP_MASK = 0x80
    DEFINITION_MASK = 0x40
    DEVELOPER_FIELDS_MASK = 0x20
    LOCAL_NUMBER_MASK = 0x0F
    COMPRESSED_LOCAL_SHIFT = 5
    COMPRESSED_LOCAL_MASK = 0x03


class _DefinitionLayout:
    HEADER_SIZE = 5
    FIELD_SIZE = 3
    ARCHITECTURE_OFFSET = 1
    GLOBAL_NUMBER_START = 2
    GLOBAL_NUMBER_END = 4
    FIELD_COUNT_OFFSET = 4
    FIELD_SIZE_OFFSET = 1


class _ByteOrder(str, Enum):
    LITTLE = "little"
    BIG = "big"


class _Architecture(IntEnum):
    LITTLE = 0
    BIG = 1

    @property
    def byteorder(self) -> _ByteOrder:
        if self is _Architecture.LITTLE:
            return _ByteOrder.LITTLE
        return _ByteOrder.BIG


@dataclass(frozen=True)
class _Definition:
    global_number: int
    payload_size: int


class _FITStream:
    def __init__(self, data: bytes) -> None:
        data_start, self.data_end = self._parse_header(data)
        self.data = data
        self.cursor = data_start
        self.definitions: dict[int, _Definition] = {}

    def scan(self) -> list[FITRecord]:
        records: list[FITRecord] = []
        while self.cursor < self.data_end:
            records.append(self._read_record())
        return records

    def _read_record(self) -> FITRecord:
        start = self.cursor
        header = self.data[self.cursor]
        self.cursor += 1

        if header & _RecordHeader.DEFINITION_MASK:
            local_number = header & _RecordHeader.LOCAL_NUMBER_MASK
            definition = self._read_definition(header)
            self.definitions[local_number] = definition
            return FITRecord(
                start=start,
                end=self.cursor,
                global_number=definition.global_number,
                is_definition=True,
                raw=self.data[start : self.cursor],
            )

        if header & _RecordHeader.COMPRESSED_TIMESTAMP_MASK:
            local_number = (
                header >> _RecordHeader.COMPRESSED_LOCAL_SHIFT
            ) & _RecordHeader.COMPRESSED_LOCAL_MASK
        else:
            local_number = header & _RecordHeader.LOCAL_NUMBER_MASK

        definition = self.definitions.get(local_number)
        if definition is None:
            raise ValueError("Data record has no message definition")
        self.cursor += definition.payload_size
        if self.cursor > self.data_end:
            raise ValueError("Truncated FIT data record")
        return FITRecord(
            start=start,
            end=self.cursor,
            global_number=definition.global_number,
            is_definition=False,
            raw=self.data[start : self.cursor],
        )

    def _read_definition(self, header: int) -> _Definition:
        cursor = self.cursor
        if cursor + _DefinitionLayout.HEADER_SIZE > self.data_end:
            raise ValueError("Truncated FIT message definition")
        try:
            architecture = _Architecture(
                self.data[cursor + _DefinitionLayout.ARCHITECTURE_OFFSET]
            )
        except ValueError as error:
            raise ValueError("Invalid FIT architecture") from error
        global_number_start = cursor + _DefinitionLayout.GLOBAL_NUMBER_START
        global_number_end = cursor + _DefinitionLayout.GLOBAL_NUMBER_END
        global_number = int.from_bytes(
            self.data[global_number_start:global_number_end],
            architecture.byteorder.value,
        )
        field_count = self.data[cursor + _DefinitionLayout.FIELD_COUNT_OFFSET]
        cursor += _DefinitionLayout.HEADER_SIZE

        payload_size = 0
        for _ in range(field_count):
            if cursor + _DefinitionLayout.FIELD_SIZE > self.data_end:
                raise ValueError("Truncated FIT field definition")
            payload_size += self.data[cursor + _DefinitionLayout.FIELD_SIZE_OFFSET]
            cursor += _DefinitionLayout.FIELD_SIZE
        if header & _RecordHeader.DEVELOPER_FIELDS_MASK:
            if cursor >= self.data_end:
                raise ValueError("Missing developer field count")
            developer_count = self.data[cursor]
            cursor += 1
            for _ in range(developer_count):
                if cursor + _DefinitionLayout.FIELD_SIZE > self.data_end:
                    raise ValueError("Truncated developer field definition")
                payload_size += self.data[cursor + _DefinitionLayout.FIELD_SIZE_OFFSET]
                cursor += _DefinitionLayout.FIELD_SIZE
        self.cursor = cursor
        return _Definition(global_number, payload_size)

    @staticmethod
    def _parse_header(data: bytes) -> tuple[int, int]:
        if (
            len(data) < _Header.MIN_FILE_SIZE
            or data[_Header.SIGNATURE_SLICE] != _Header.SIGNATURE
        ):
            raise ValueError("Invalid FIT header")
        header_size = data[_Header.SIZE_INDEX]
        if header_size not in _Header.SUPPORTED_SIZES:
            raise ValueError(f"Unsupported FIT header size: {header_size}")
        data_size = int.from_bytes(
            data[_Header.DATA_SIZE_SLICE], _ByteOrder.LITTLE.value
        )
        data_end = header_size + data_size
        if data_end + _Header.CRC_SIZE != len(data):
            raise ValueError("FIT data size does not match file length")
        return header_size, data_end


def scan_fit(data: bytes) -> list[FITRecord]:
    return _FITStream(data).scan()
