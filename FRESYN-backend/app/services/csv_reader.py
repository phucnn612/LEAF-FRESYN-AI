"""Bounded structural CSV reader; semantic validation belongs to fresyn_ml."""

import csv
from dataclasses import dataclass
from hashlib import sha256
from io import StringIO
from typing import BinaryIO

MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_DATA_ROWS = 100_000
MAX_COLUMNS = 53

# csv's process-wide default field limit is smaller than an allowed CSV file.
# Raise it once; the reader below still bounds the entire file to 20 MiB.
csv.field_size_limit(max(csv.field_size_limit(), MAX_FILE_BYTES))


class CsvFileRejected(ValueError):
    """Structural rejection reason, to be mapped to file_rejected at the API."""

    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(reason)


@dataclass
class ParsedCsv:
    columns: tuple[str, ...]
    rows: list[tuple[str, ...]]
    file_sha256: str


def read_csv(stream: BinaryIO) -> ParsedCsv:
    """Read from the current stream position without closing the caller's file.

    Values stay strings, including empty cells and leading zeros. No database
    access or semantic column/type validation is performed here.
    """
    chunks = []
    size = 0
    while chunk := stream.read(min(64 * 1024, MAX_FILE_BYTES + 1 - size)):
        size += len(chunk)
        if size > MAX_FILE_BYTES:
            raise CsvFileRejected("file_too_large")
        chunks.append(chunk)
    content = b"".join(chunks)
    try:
        decoded = content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise CsvFileRejected("invalid_encoding") from error
    if "\x00" in decoded:
        raise CsvFileRejected("invalid_csv")

    reader = csv.reader(StringIO(decoded, newline=""), delimiter=",", strict=True)
    try:
        header = next(reader, None)
        if not header:
            raise CsvFileRejected("invalid_csv")
        if len(header) > MAX_COLUMNS:
            raise CsvFileRejected("too_many_columns")
        if len(set(header)) != len(header):
            raise CsvFileRejected("duplicate_header")
        rows = []
        for row in reader:
            if len(row) != len(header):
                raise CsvFileRejected("inconsistent_column_count")
            if len(rows) == MAX_DATA_ROWS:
                raise CsvFileRejected("too_many_rows")
            rows.append(tuple(row))
    except csv.Error as error:
        raise CsvFileRejected("invalid_csv") from error
    return ParsedCsv(tuple(header), rows, sha256(content).hexdigest())
