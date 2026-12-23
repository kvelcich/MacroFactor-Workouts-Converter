from enum import Enum, IntEnum


class Header:
    MIN_FILE_SIZE = 14
    SUPPORTED_SIZES = (12, 14)
    WITH_CRC_SIZE = 14
    SIGNATURE = b".FIT"
    SIGNATURE_SLICE = slice(8, 12)
    DATA_SIZE_SLICE = slice(4, 8)
    DATA_SIZE_LENGTH = 4
    CRC_SIZE = 2
    CRC_SLICE = slice(12, 14)
    SIZE_INDEX = 0


class RecordHeader:
    COMPRESSED_TIMESTAMP_MASK = 0x80
    DEFINITION_MASK = 0x40
    DEVELOPER_FIELDS_MASK = 0x20
    LOCAL_NUMBER_MASK = 0x0F
    COMPRESSED_LOCAL_SHIFT = 5
    COMPRESSED_LOCAL_MASK = 0x03


class DefinitionLayout:
    HEADER_SIZE = 5
    FIELD_SIZE = 3
    ARCHITECTURE_OFFSET = 1
    GLOBAL_NUMBER_START = 2
    GLOBAL_NUMBER_END = 4
    FIELD_COUNT_OFFSET = 4
    FIELD_SIZE_OFFSET = 1


class ByteOrder(str, Enum):
    LITTLE = "little"
    BIG = "big"


class Architecture(IntEnum):
    LITTLE = 0
    BIG = 1

    @property
    def byteorder(self) -> ByteOrder:
        if self is Architecture.LITTLE:
            return ByteOrder.LITTLE
        return ByteOrder.BIG
