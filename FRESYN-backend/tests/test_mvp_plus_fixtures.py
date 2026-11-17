"""Independent checks for simulated P1 data; no database fixtures are requested."""

from collections import Counter, defaultdict
import csv
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import subprocess
from statistics import mean, pstdev
import sys
import xml.etree.ElementTree as ET
import zipfile

import pytest


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures/mvp_plus"
PRODUCTS = {
    "00123": ("Rau muống", "bó"), "00456": ("Rau muống", "bó"),
    "01001": ("Cải ngọt", "kg"), "02002": ("Cà chua", "kg"),
    "03003": ("Thịt heo ba chỉ", "kg"), "04004": ("Trứng gà", "hộp"),
}
FILES = [
    "f01_ban_hang_ngay.csv", "f02_ban_hang_bo_sung.csv", "f03_giao_dich_pos.csv",
    "f04_kiem_ke.csv", "f05_nhap_hang.csv", "f06_so_cua_hang.xlsx",
    "f07_cot_mo_ho.csv", "f08_hong.xlsx", "f09_ngay_mo_ho.csv",
    "expected/f03_tong_ngay.csv", "expected.json",
]
NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
ERRORS = [
    {"row": 2, "column": "C", "code": "formula_without_value"},
    {"row": 3, "column": "C", "code": "negative_quantity"},
    {"row": 4, "column": "A", "code": "unknown_product"},
    {"row": 5, "column": "B", "code": "invalid_date"},
    {"row": 6, "column": "D", "code": "unit_conflict"},
    {"row": 7, "column": "C", "code": "invalid_number"},
]


def read_csv(filename):
    with (FIXTURES / filename).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def manifest():
    return json.loads((FIXTURES / "expected.json").read_text(encoding="utf-8"))


def daily(filename):
    return {(row["Mã hàng"], datetime.strptime(row["Ngày"], "%d/%m/%Y").date()):
            Decimal(row["SL bán"]) for row in read_csv(filename)}


def aggregate_transactions():
    # QT-02: use local UTC+07 business dates, never an implicit UTC date.
    local = timezone(timedelta(hours=7))
    groups = {}
    for row in read_csv(FILES[2]):
        moment = datetime.strptime(row["Thời gian"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=local)
        key = (row["Mã hàng"], moment.date())
        if key not in groups:
            groups[key] = dict(quantity=Decimal(0), unit=row["ĐVT"], completed=0, cancelled=0, returned=0)
        group = groups[key]
        status = row["Trạng thái"]
        if status == "Hoàn thành":
            group["quantity"] += Decimal(row["SL"])
            group["completed"] += 1
        elif status == "Đã hủy":
            group["cancelled"] += 1
        elif status == "Trả hàng":
            group["returned"] += 1
        else:
            raise AssertionError(status)
    return groups


class MergeSimulation:
    """Only the source deduplication, overlap and cutoff rules needed by S1–S5."""

    def __init__(self):
        self.active = {}
        self.sources = set()
        self.conflicts = set()

    def ingest(self, filename, incoming):
        digest = hashlib.sha256((FIXTURES / filename).read_bytes()).digest()
        if digest in self.sources:
            return "duplicate_source", 0
        self.sources.add(digest)
        inserted = 0
        for key, value in incoming.items():
            if key in self.active:
                self.conflicts.add(key)  # Equal quantities still conflict.
            else:
                self.active[key] = value
                inserted += 1
        return "inspectable", inserted

    def keep_existing(self):
        self.conflicts.clear()

    def state(self):
        by_day = defaultdict(set)
        for product, day in self.active:
            by_day[day].add(product)
        cursor = min(by_day)
        cutoff = None
        while by_day.get(cursor) == set(PRODUCTS):
            cutoff = cursor
            cursor += timedelta(days=1)
        assert cutoff is not None
        return dict(active=len(self.active), cutoff=cutoff.isoformat(),
                    target_date=(cutoff + timedelta(days=1)).isoformat(),
                    conflicts=[dict(product=p, business_date=d.isoformat()) for p, d in sorted(self.conflicts)],
                    ml_enabled=not bool(self.conflicts),
                    lock_reasons=["unresolved_conflict"] if self.conflicts else [],
                    warnings=["incomplete_cutoff"] if max(by_day) > cutoff else [])


def test_regeneration_is_byte_identical(tmp_path):
    subprocess.run([sys.executable, str(ROOT / "scripts/make_mvp_plus_fixtures.py"), "--out", str(tmp_path)], check=True, cwd=ROOT)
    generated = sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*") if path.is_file())
    assert generated == sorted(FILES)
    for filename in FILES:
        assert (FIXTURES / filename).read_bytes() == (tmp_path / filename).read_bytes(), filename


def test_ground_truth_schema_hashes_and_encodings():
    expected = manifest()
    assert set(expected) == {"fixture_version", "store_timezone", "files", "scenarios"}
    assert expected["fixture_version"] == "1"
    assert expected["store_timezone"] == "Asia/Ho_Chi_Minh"
    assert set(expected["scenarios"]) == {f"S{i}" for i in range(1, 11)}
    assert {entry["file"] for entry in expected["files"]} == set(FILES) - {"expected.json"}
    raw = (FIXTURES / "expected.json").read_bytes()
    assert raw == (json.dumps(expected, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    for entry in expected["files"]:
        filename = entry["file"]
        data = (FIXTURES / filename).read_bytes()
        assert entry["sha256"] == hashlib.sha256(data).hexdigest()
        assert entry["format"] == Path(filename).suffix[1:]
        assert entry["split"] == ("tune" if filename in (FILES[0], FILES[2], FILES[3], FILES[9]) else "eval")
        assert entry["expected_status"] == ("file_rejected" if filename == FILES[7] else "inspectable")
        if filename.endswith(".csv"):
            encoding = "utf-8-sig" if filename in (FILES[0], FILES[1], FILES[8]) else "utf-8"
            assert entry["encoding"] == encoding
            assert data.startswith(b"\xef\xbb\xbf") == (encoding == "utf-8-sig")
            assert b"\n" not in data.replace(b"\r\n", b"")
            data.decode(encoding)
            assert entry["sheets"][0]["data_rows"] == len(read_csv(filename))
        else:
            assert entry["encoding"] is None
        for sheet in entry["sheets"]:
            assert set(sheet) == {"name", "index", "hidden", "data_rows", "source_type", "grain", "needs_confirmation", "date_format", "columns", "critical", "warnings", "cases"}
            assert sheet["date_format"] in {"dd/mm/yyyy", "iso", "excel_serial", "ambiguous"}
            for column in sheet["columns"]:
                assert set(column) == {"source", "target", "candidates"}


def test_csv_counts_dates_units_and_keys():
    for filename, count in [(FILES[0], 360), (FILES[1], 10), (FILES[3], 18),
                            (FILES[4], 20), (FILES[6], 18), (FILES[8], 72)]:
        assert len(read_csv(filename)) == count
    base = read_csv(FILES[0])
    assert list(base[0]) == ["Mã hàng", "Tên hàng", "Ngày", "SL bán", "ĐVT"]
    assert len(daily(FILES[0])) == 360
    days = defaultdict(set)
    for row in base:
        days[datetime.strptime(row["Ngày"], "%d/%m/%Y").date()].add(row["Mã hàng"])
        assert (row["Tên hàng"], row["ĐVT"]) == PRODUCTS[row["Mã hàng"]]
    assert set(days) == {date(2026, 8, 1) + timedelta(days=i) for i in range(60)}
    assert all(codes == set(PRODUCTS) for codes in days.values())
    first, additional = daily(FILES[0]), daily(FILES[1])
    assert set(additional) == {(p, date(2026, 7, 31)) for p in PRODUCTS} | {
        ("00123", date(2026, 9, 30)), ("01001", date(2026, 9, 30)),
        ("02002", date(2026, 9, 29)), ("03003", date(2026, 9, 28))}
    assert additional["02002", date(2026, 9, 29)] != first["02002", date(2026, 9, 29)]
    assert additional["03003", date(2026, 9, 28)] == first["03003", date(2026, 9, 28)]
    for filename, field in [(FILES[0], "SL bán"), (FILES[1], "SL bán"), (FILES[2], "SL"), (FILES[8], "SL bán")]:
        rows = read_csv(filename)
        for row in rows:
            assert re.fullmatch(r"\d+\.\d" if row["ĐVT"] == "kg" else r"\d+", row[field])
    for filename, id_field in [(FILES[2], "Số HĐ"), (FILES[4], "Số phiếu")]:
        rows = read_csv(filename)
        assert len({(r[id_field], r["Dòng"]) for r in rows}) == len(rows)
    assert all(datetime.strptime(r["Ngày nhập"], "%Y-%m-%d").date().strftime("%Y-%m") == "2026-09" for r in read_csv(FILES[4]))
    assert {r["Ngày"] for r in read_csv(FILES[8])} == {f"{d:02d}/04/2026" for d in range(1, 13)}


def test_independent_transaction_aggregation():
    groups = aggregate_transactions()
    assert len(groups) == 43
    assert set(groups) == {(p, date(2026, 9, 30) + timedelta(days=i)) for p in PRODUCTS for i in range(7)} | {("01001", date(2026, 9, 29))}
    assert all(g["completed"] >= 2 for g in groups.values())
    assert all(g["quantity"] > 0 for g in groups.values())
    assert sum(g["cancelled"] for g in groups.values()) > 0
    assert sum(g["returned"] for g in groups.values()) > 0
    times = {r["Thời gian"].split()[1] for r in read_csv(FILES[2])}
    assert {"23:59:59", "00:00:01"} <= times
    expected_rows = []
    for (product, day), group in sorted(groups.items()):
        total = group["quantity"]
        expected_rows.append(dict(product_code=product, business_date=day.isoformat(),
            quantity_sold=f"{total:.1f}" if group["unit"] == "kg" else str(int(total)), unit=group["unit"],
            completed_lines=str(group["completed"]), cancelled_lines=str(group["cancelled"]), return_lines=str(group["returned"])))
    assert read_csv(FILES[9]) == expected_rows


def test_realistic_sales_and_transactions():
    # Inspect exported values independently; do not import the generator.
    first = daily(FILES[0])
    levels = dict(zip(PRODUCTS, [30, 12, 8, 10, 5, 18], strict=True))
    prices = dict(zip(PRODUCTS, [10000, 10000, 25000, 30000, 140000, 38000], strict=True))
    for product in PRODUCTS:
        values = [(day, float(qty)) for (code, day), qty in first.items() if code == product]
        weekend = mean(qty for day, qty in values if day.weekday() >= 5)
        monday = mean(qty for day, qty in values if day.weekday() == 0)
        regular = mean(qty for day, qty in values if 1 <= day.weekday() <= 4)
        assert weekend > monday
        assert 0.8 * levels[product] <= regular <= 1.2 * levels[product]
        quantities = [qty for _, qty in values]
        assert pstdev(quantities) / mean(quantities) < 0.5
        assert sum(qty == 0 for qty in quantities) <= (1 if product == "03003" else 0)
    rows = read_csv(FILES[2])
    statuses = Counter(row["Trạng thái"] for row in rows)
    assert (statuses["Đã hủy"] + statuses["Trả hàng"]) / len(rows) < 0.1
    assert 0.025 <= statuses["Đã hủy"] / len(rows) <= 0.035
    assert 0.01 <= statuses["Trả hàng"] / len(rows) <= 0.02
    assert len({row["Đơn giá"] for row in rows}) >= 3
    boundary_days = set()
    invoices = defaultdict(list)
    peak_lines = 0
    for row in rows:
        qty = Decimal(row["SL"])
        assert Decimal("0.3") <= qty <= 2 if row["ĐVT"] == "kg" else 1 <= qty <= 4
        assert int(row["Đơn giá"]) == prices[row["Mã hàng"]]
        moment = datetime.fromisoformat(row["Thời gian"])
        clock = moment.strftime("%H:%M:%S")
        if clock in {"00:00:01", "23:59:59"}:
            boundary_days.add(moment.date())
        else:
            assert "06:00:00" <= clock <= "21:00:00"
        peak_lines += moment.hour in {7, 8, 16, 17, 18}
        invoices[row["Số HĐ"]].append(row)
    assert 1 <= len(boundary_days) <= 2
    assert peak_lines / len(rows) > 0.5
    assert any(len({row["Mã hàng"] for row in invoice}) > 1 for invoice in invoices.values())
    for invoice in invoices.values():
        assert sorted(int(row["Dòng"]) for row in invoice) == list(range(1, len(invoice) + 1))
        assert len({row["Thời gian"] for row in invoice}) == 1
    groups = aggregate_transactions()
    additional = daily(FILES[1])
    for key in set(groups) & set(first):
        assert groups[key]["quantity"] == first[key]
    for key in set(groups) & set(additional):
        assert groups[key]["quantity"] == additional[key]
    conflict = ("02002", date(2026, 9, 29))
    assert additional[conflict] >= first[conflict] * Decimal("1.5")


def test_realistic_stock_and_purchases():
    first = daily(FILES[0])
    prices = dict(zip(PRODUCTS, [10000, 10000, 25000, 30000, 140000, 38000], strict=True))
    for row in read_csv(FILES[3]):
        key = (row["Mã hàng"], datetime.fromisoformat(row["Thời điểm kiểm kê"]).date())
        assert 0 <= Decimal(row["Tồn cuối"]) <= first[key] * Decimal("0.3")
    purchases = read_csv(FILES[4])
    assert 2 <= len({row["Nhà cung cấp"] for row in purchases}) <= 3
    for row in purchases:
        key = (row["Mã hàng"], date.fromisoformat(row["Ngày nhập"]))
        assert first[key] <= Decimal(row["Số lượng"]) <= first[key] * Decimal("1.5")
        assert Decimal("0.65") <= Decimal(row["Đơn giá"]) / prices[key[0]] <= Decimal("0.75")
    with zipfile.ZipFile(FIXTURES / FILES[5]) as archive:
        for row, purchase in zip(cells(archive, 5)[1:], purchases[:3], strict=True):
            assert row["E"] == purchase["Số lượng"]
            assert row["F"] == Decimal(purchase["Đơn giá"])


@pytest.mark.parametrize("scenario,with_f02,with_f03,inserted,active,cutoff,target,conflicts", [
    ("S1", False, False, 360, 360, "2026-09-29", "2026-09-30", []),
    ("S2", True, False, 8, 368, "2026-09-29", "2026-09-30", [("02002", "2026-09-29"), ("03003", "2026-09-28")]),
    ("S3", False, True, 42, 402, "2026-10-06", "2026-10-07", [("01001", "2026-09-29")]),
    ("S4", True, True, 40, 408, "2026-10-06", "2026-10-07", [("00123", "2026-09-30"), ("01001", "2026-09-29"), ("01001", "2026-09-30"), ("02002", "2026-09-29"), ("03003", "2026-09-28")]),
])
def test_independent_merge(scenario, with_f02, with_f03, inserted, active, cutoff, target, conflicts):
    simulation = MergeSimulation()
    _, actual_inserted = simulation.ingest(FILES[0], daily(FILES[0]))
    if with_f02:
        _, actual_inserted = simulation.ingest(FILES[1], daily(FILES[1]))
    if with_f03:
        _, actual_inserted = simulation.ingest(FILES[2], {k: v["quantity"] for k, v in aggregate_transactions().items()})
    assert actual_inserted == inserted
    result = simulation.state()
    assert result["active"] == active
    assert result["cutoff"] == cutoff
    assert result["target_date"] == target
    assert result["conflicts"] == [dict(product=p, business_date=d) for p, d in conflicts]
    assert len(result["conflicts"]) == {"S1": 0, "S2": 2, "S3": 1, "S4": 5}[scenario]
    ground = manifest()["scenarios"][scenario]
    for key, value in result.items():
        if key == "warnings" and scenario == "S3":
            assert ground[key] == ["return_lines_excluded"]
        else:
            assert ground[key] == value
    if scenario != "S1":
        assert ground["inserted"] == inserted
        assert result["lock_reasons"] == ["unresolved_conflict"]
    if scenario in ("S2", "S3"):
        simulation.keep_existing()
        assert simulation.state() == ground["after_keep_existing"]
        assert simulation.state()["ml_enabled"] is True


def cells(archive, index):
    root = ET.fromstring(archive.read(f"xl/worksheets/sheet{index}.xml"))
    rows = []
    for row in root.findall("s:sheetData/s:row", NS):
        values = {}
        for cell in row.findall("s:c", NS):
            if cell.get("t") == "inlineStr":
                value = cell.findtext("s:is/s:t", namespaces=NS)
            elif cell.find("s:f", NS) is not None:
                value = "FORMULA" if cell.find("s:v", NS) is None else cell.findtext("s:v", namespaces=NS)
            else:
                value = Decimal(cell.findtext("s:v", namespaces=NS))
            values[re.sub(r"\d", "", cell.get("r"))] = value
        rows.append(values)
    return rows


def detect_critical(rows):
    errors = []
    for index, row in enumerate(rows[1:], 2):
        for col in ("A", "B", "C", "D"):
            value = row[col]
            code = None
            if col == "A" and value not in PRODUCTS:
                code = "unknown_product"
            elif col == "B" and not isinstance(value, Decimal):
                try:
                    datetime.strptime(value, "%d/%m/%Y")
                except ValueError:
                    code = "invalid_date"
            elif col == "C":
                if value == "FORMULA":
                    code = "formula_without_value"
                elif not isinstance(value, Decimal):
                    code = "invalid_number"
                elif value < 0:
                    code = "negative_quantity"
            elif col == "D" and row["A"] in PRODUCTS and value != PRODUCTS[row["A"]][1]:
                code = "unit_conflict"
            if code:
                errors.append(dict(row=index, column=col, code=code))
    return errors


def test_workbook_structure_values_and_six_errors():
    ground = next(e for e in manifest()["files"] if e["file"] == FILES[5])
    with zipfile.ZipFile(FIXTURES / FILES[5]) as archive:
        expected_entries = ["[Content_Types].xml", "_rels/.rels", "xl/workbook.xml", "xl/_rels/workbook.xml.rels", "xl/styles.xml"] + [f"xl/worksheets/sheet{i}.xml" for i in range(1, 6)]
        assert archive.namelist() == expected_entries
        assert archive.testzip() is None
        for entry in archive.infolist():
            assert entry.date_time == (1980, 1, 1, 0, 0, 0)
            assert entry.compress_type == zipfile.ZIP_DEFLATED
            ET.fromstring(archive.read(entry.filename))
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        assert "date1904" not in archive.read("xl/workbook.xml").decode()
        sheets = workbook.findall("s:sheets/s:sheet", NS)
        assert [s.get("name") for s in sheets] == ["BanHang", "TonKho", "DanhMuc", "Loi", "Nhap_cu"]
        assert [s.get("state", "visible") for s in sheets] == ["visible", "visible", "visible", "visible", "hidden"]
        for index, count in enumerate([42, 6, 7, 6, 3], 1):
            assert len(cells(archive, index)) - 1 == count
            assert ground["sheets"][index - 1]["data_rows"] == count
        assert cells(archive, 1)[0] == dict(A="SKU", B="Date", C="Qty sold", D="UoM")
        assert cells(archive, 2)[0] == dict(A="SKU", B="Counted at", C="On hand", D="UoM")
        assert {r["A"] for r in cells(archive, 3)[1:]} == set(PRODUCTS) | {"05005"}
        assert [s["critical"] for s in ground["sheets"]] == [[], [], [], ERRORS, []]
        assert detect_critical(cells(archive, 4)) == ERRORS
        assert detect_critical(cells(archive, 1)) == []
        formula = ET.fromstring(archive.read("xl/worksheets/sheet4.xml")).find(".//s:c[@r='C2']", NS)
        assert formula.find("s:f", NS) is not None
        assert formula.find("s:v", NS) is None
        styles = ET.fromstring(archive.read("xl/styles.xml"))
        assert [c.get("numFmtId") for c in styles.findall("s:cellXfs/s:xf", NS)] == ["0", "14", "164"]
        assert styles.find("s:numFmts/s:numFmt[@numFmtId='164']", NS).get("formatCode") == "yyyy-mm-dd hh:mm:ss"
        for i in (1, 4):
            root = ET.fromstring(archive.read(f"xl/worksheets/sheet{i}.xml"))
            for row in root.findall("s:sheetData/s:row", NS)[1:]:
                cell = row.find("s:c[@r='B" + row.get("r") + "']", NS)
                if i == 4 and row.get("r") == "5":
                    continue
                assert cell.get("s") == "1"
                assert cell.get("t") is None
        base = date(1899, 12, 30)
        by_day = Counter(base + timedelta(days=int(r["B"])) for r in cells(archive, 1)[1:])
        assert by_day == Counter({date(2026, 10, 7) + timedelta(days=i): 6 for i in range(7)})
        for row in cells(archive, 2)[1:]:
            moment = datetime(1899, 12, 30) + timedelta(days=float(row["B"]))
            assert abs((moment - datetime(2026, 10, 13, 21)).total_seconds()) < 0.001
        stock_xml = ET.fromstring(archive.read("xl/worksheets/sheet2.xml"))
        assert stock_xml.find(".//s:c[@r='B2']", NS).get("s") == "2"
    assert (FIXTURES / FILES[7]).read_bytes() == (FIXTURES / FILES[5]).read_bytes()[:200]
    assert len((FIXTURES / FILES[7]).read_bytes()) == 200
    with pytest.raises(zipfile.BadZipFile):
        with zipfile.ZipFile(FIXTURES / FILES[7]):
            pass


def test_other_scenarios():
    scenarios = manifest()["scenarios"]
    simulation = MergeSimulation()
    simulation.ingest(FILES[0], daily(FILES[0]))
    assert simulation.ingest(FILES[0], daily(FILES[0])) == ("duplicate_source", 0)
    assert len(simulation.active) == scenarios["S5"]["active"] == 360
    assert scenarios["S5"]["second_status"] == "duplicate_source"
    snapshots = read_csv(FILES[3])
    for product in PRODUCTS:
        matching = [r for r in snapshots if r["Mã hàng"] == product and r["Thời điểm kiểm kê"] <= "2026-09-29 23:00:00"]
        assert len(matching) == 3
        latest = max(matching, key=lambda r: r["Thời điểm kiểm kê"])
        assert latest["Thời điểm kiểm kê"] == scenarios["S6"]["selected_observed_at"] == "2026-09-29 20:00:00"
    assert scenarios["S6"]["observations"] == 18
    assert scenarios["S6"]["purchase_quantity"] == "unavailable"
    assert scenarios["S7"]["sheet_count"] == 5
    assert scenarios["S7"]["hidden_skipped"] == ["Nhap_cu"]
    assert scenarios["S7"]["critical"] == ERRORS
    assert scenarios["S8"]["active"] == 0
    assert scenarios["S8"]["status"] == "needs_confirmation"
    ambiguous = next(e for e in manifest()["files"] if e["file"] == FILES[6])["sheets"][0]
    assert ambiguous["needs_confirmation"] is True
    assert ambiguous["source_type"] is None
    assert ambiguous["columns"][2] == dict(source="SL xuất", target=None, candidates=["quantity_sold", "quantity"])
    assert scenarios["S9"]["reject_reason"] == "corrupt_workbook"
    rejected = next(e for e in manifest()["files"] if e["file"] == FILES[7])
    assert rejected["reject_reason"] == "corrupt_workbook"
    assert scenarios["S10"]["date_format"] == "ambiguous"
    assert scenarios["S10"]["history_days"] == 12
    assert scenarios["S10"]["demand_forecast"] in {"limited", "unavailable"}
    assert scenarios["S10"]["reason"] == "short_history"
