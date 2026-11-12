from hashlib import sha256
from io import BytesIO

import pytest

from app.services import csv_reader
from app.services.csv_reader import CsvFileRejected, read_csv


def test_preserves_utf8_bom_leading_zeroes_empty_cells_and_quoted_values():
    content = ('\ufeffproduct_code,date,sale_qty,quantity_unit,product_name\r\n'
               '001,2026-11-01,0.1000005,kg,"Rau, cải"\r\n'
               '002,2026-11-01,0,kg,\r\n').encode()
    stream = BytesIO(content)
    parsed = read_csv(stream)
    assert parsed.columns == ("product_code", "date", "sale_qty", "quantity_unit", "product_name")
    assert parsed.rows == [
        ("001", "2026-11-01", "0.1000005", "kg", "Rau, cải"),
        ("002", "2026-11-01", "0", "kg", ""),
    ]
    assert parsed.file_sha256 == sha256(content).hexdigest()
    assert not stream.closed


def test_does_not_validate_or_normalize_semantic_values():
    parsed = read_csv(BytesIO(b'unknown,sale_qty\n NA ,1e3\n'))
    assert parsed.rows == [(" NA ", "1e3")]
    assert read_csv(BytesIO(b'product_code,date,sale_qty,quantity_unit\n')).rows == []


@pytest.mark.parametrize("content,reason", [
    (b"", "invalid_csv"),
    (b"\xef\xbb\xbf", "invalid_csv"),
    (b"a\n\xff\n", "invalid_encoding"),
    (b"a\nx\x00y\n", "invalid_csv"),
    (b'a\n"unterminated\n', "invalid_csv"),
    (b"a,a\n1,2\n", "duplicate_header"),
    (b"a,b\n1\n", "inconsistent_column_count"),
    (b"a,b\n1,2,3\n", "inconsistent_column_count"),
    (b"a,b\n\n", "inconsistent_column_count"),
])
def test_rejects_malformed_files(content, reason):
    with pytest.raises(CsvFileRejected) as error:
        read_csv(BytesIO(content))
    assert error.value.reason == reason


def test_file_size_limit_accepts_boundary_and_reads_at_most_one_extra_byte(monkeypatch):
    monkeypatch.setattr(csv_reader, "MAX_FILE_BYTES", 8)
    assert read_csv(BytesIO(b"a\n12345\n")).rows == [("12345",)]
    stream = BytesIO(b"a\n" + b"x" * 100)
    with pytest.raises(CsvFileRejected, match="file_too_large"):
        read_csv(stream)
    assert stream.tell() == 9


def test_allows_a_field_larger_than_stdlib_default_within_file_limit():
    value = "x" * 150_000
    assert read_csv(BytesIO(f"product_name\n{value}\n".encode())).rows == [(value,)]


def test_data_row_limit_excludes_header():
    content = b"a\n" + b"x\n" * 100_000
    assert len(read_csv(BytesIO(content)).rows) == 100_000
    with pytest.raises(CsvFileRejected, match="too_many_rows"):
        read_csv(BytesIO(content + b"x\n"))


def test_column_limit():
    header = ",".join(f"column_{i}" for i in range(53))
    assert len(read_csv(BytesIO((header + "\n").encode())).columns) == 53
    with pytest.raises(CsvFileRejected, match="too_many_columns"):
        read_csv(BytesIO((header + ",extra\n").encode()))
