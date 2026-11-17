"""Generate simulated MVP+ P1 inputs; no real POS data or third-party packages."""

import argparse
import csv
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import random
from xml.sax.saxutils import escape
import zipfile


PRODUCTS = [
    ("00123", "Rau muống", "bó"),
    ("00456", "Rau muống", "bó"),
    ("01001", "Cải ngọt", "kg"),
    ("02002", "Cà chua", "kg"),
    ("03003", "Thịt heo ba chỉ", "kg"),
    ("04004", "Trứng gà", "hộp"),
]
DAILY = ["Mã hàng", "Tên hàng", "Ngày", "SL bán", "ĐVT"]
PURCHASE = ["Số phiếu", "Dòng", "Ngày nhập", "Mã hàng", "Số lượng", "Đơn giá", "ĐVT", "Nhà cung cấp"]
NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
F03_TOTAL = "expected/f03_tong_ngay.csv"
LEVELS = dict(zip([p[0] for p in PRODUCTS], [30, 12, 8, 10, 5, 18], strict=True))
PRICES = dict(zip([p[0] for p in PRODUCTS], [10000, 10000, 25000, 30000, 140000, 38000], strict=True))


def write_csv(path, header, rows, encoding="utf-8"):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding=encoding, newline="") as stream:
        writer = csv.writer(stream, lineterminator="\r\n")
        writer.writerow(header)
        writer.writerows(rows)


def rounded(value, unit):
    return f"{value:.1f}" if unit == "kg" else str(round(value))


def demand(code, day):
    # Per-key seeds keep overlapping sources identical, independent of call order.
    rng = random.Random(f"20260929:{code}:{day.isoformat()}")
    unit = next(p[2] for p in PRODUCTS if p[0] == code)
    if code == "03003" and day == date(2026, 8, 18):
        return "0.0"
    weekly = 1.25 if day.weekday() >= 5 else 0.9 if day.weekday() == 0 else 1
    return rounded(LEVELS[code] * weekly * rng.uniform(0.8, 1.2), unit)


def stock(rng, code, day, unit):
    # Floor rather than round so even integer stock stays within 30%.
    scale = 10 if unit == "kg" else 1
    value = int(float(demand(code, day)) * rng.uniform(0, 0.3) * scale) / scale
    return rounded(value, unit)


def transaction_parts(rng, total, unit):
    scale, minimum, maximum = (10, 3, 20) if unit == "kg" else (1, 1, 4)
    remaining = int(Decimal(total) * scale)
    parts = []
    while remaining:
        choices = [n for n in range(minimum, min(maximum, remaining) + 1)
                   if remaining - n == 0 or remaining - n >= minimum]
        amount = rng.choice(choices)
        parts.append(rounded(amount / scale, unit))
        remaining -= amount
    return parts


def serial(value):
    # All fixture dates are after Excel's fictitious 1900-02-29.
    if isinstance(value, datetime):
        return format((value - datetime(1899, 12, 30)).total_seconds() / 86400, ".10f")
    return str((value - date(1899, 12, 30)).days)


def worksheet(rows):
    xml = [f'<worksheet xmlns="{NS}"><sheetData>']
    for row_index, row in enumerate(rows, 1):
        xml.append(f'<row r="{row_index}">')
        for column, value in enumerate(row):
            ref = f"{chr(65 + column)}{row_index}"
            if isinstance(value, (date, datetime)):
                style = 2 if isinstance(value, datetime) else 1
                xml.append(f'<c r="{ref}" s="{style}"><v>{serial(value)}</v></c>')
            elif isinstance(value, tuple):
                xml.append(f'<c r="{ref}"><f>{escape(value[0])}</f></c>')
            elif isinstance(value, (int, Decimal)):
                xml.append(f'<c r="{ref}"><v>{value}</v></c>')
            else:
                xml.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(value)}</t></is></c>')
        xml.append('</row>')
    return ''.join(xml) + '</sheetData></worksheet>'


def write_workbook(path, sheets):
    package = "http://schemas.openxmlformats.org/package/2006/relationships"
    content = "http://schemas.openxmlformats.org/package/2006/content-types"
    overrides = ''.join(
        f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        for i in range(1, 6)
    )
    entries = {
        "[Content_Types].xml": f'<Types xmlns="{content}"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>{overrides}</Types>',
        "_rels/.rels": f'<Relationships xmlns="{package}"><Relationship Id="rId1" Type="{REL}/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        "xl/workbook.xml": f'<workbook xmlns="{NS}" xmlns:r="{REL}"><sheets>' + ''.join(
            f'<sheet name="{name}" sheetId="{i}" r:id="rId{i}"' + (' state="hidden"' if name == "Nhap_cu" else '') + '/>'
            for i, (name, _) in enumerate(sheets, 1)
        ) + '</sheets></workbook>',
        "xl/_rels/workbook.xml.rels": f'<Relationships xmlns="{package}">' + ''.join(
            f'<Relationship Id="rId{i}" Type="{REL}/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1, 6)
        ) + f'<Relationship Id="rId6" Type="{REL}/styles" Target="styles.xml"/></Relationships>',
        "xl/styles.xml": f'<styleSheet xmlns="{NS}"><numFmts count="1"><numFmt numFmtId="164" formatCode="yyyy-mm-dd hh:mm:ss"/></numFmts><fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts><fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="3"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="14" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/><xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>',
    }
    entries.update({f"xl/worksheets/sheet{i}.xml": worksheet(rows) for i, (_, rows) in enumerate(sheets, 1)})
    with zipfile.ZipFile(path, "w") as archive:
        for name, xml in entries.items():
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 0
            info.external_attr = 0o600 << 16
            archive.writestr(info, ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + xml).encode("utf-8"))


def sheet_metadata(name, index, rows, source_type, grain, date_format, header, targets,
                   cases, *, hidden=False, confirmation=False, critical=None, warnings=None):
    return dict(name=name, index=index, hidden=hidden, data_rows=rows,
                source_type=source_type, grain=grain, needs_confirmation=confirmation,
                date_format=date_format,
                columns=[dict(source=source, target=target, candidates=[]) for source, target in zip(header, targets, strict=True)],
                critical=critical or [], warnings=warnings or [], cases=cases)


def generate(out):
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(20260929)
    files = []

    def register(filename, sheets, *, rejected=False):
        number = int(filename[1:3])
        entry = dict(file=filename, sha256=hashlib.sha256((out / filename).read_bytes()).hexdigest(),
                     format=Path(filename).suffix[1:],
                     encoding=("utf-8-sig" if number in (1, 2, 9) else "utf-8") if filename.endswith(".csv") else None,
                     split="tune" if number in (1, 3, 4) else "eval",
                     expected_status="file_rejected" if rejected else "inspectable", sheets=sheets)
        if rejected:
            entry["reject_reason"] = "corrupt_workbook"
        files.append(entry)

    daily_targets = ["product_code", "product_name", "business_date", "quantity_sold", "unit"]

    def daily_file(filename, rows, cases, ambiguous=False):
        write_csv(out / filename, DAILY, rows, "utf-8-sig")
        register(filename, [sheet_metadata(None, 0, len(rows), "sales_daily", "product_day", "ambiguous" if ambiguous else "dd/mm/yyyy",
                                         DAILY, daily_targets, cases, confirmation=ambiguous)])

    rows = []
    for offset in range(60):
        day = date(2026, 8, 1) + timedelta(days=offset)
        for code, name, unit in PRODUCTS:
            qty = demand(code, day)
            rows.append([code, name, day.strftime("%d/%m/%Y"), qty, unit])
    daily_file("f01_ban_hang_ngay.csv", rows, [2, 5, 9])
    rows = []
    for code, day in [("00123", date(2026, 9, 30)), ("01001", date(2026, 9, 30)), ("02002", date(2026, 9, 29)), ("03003", date(2026, 9, 28))] + [(p[0], date(2026, 7, 31)) for p in PRODUCTS]:
        _, name, unit = next(p for p in PRODUCTS if p[0] == code)
        qty = demand(code, day)
        if code == "02002" and day == date(2026, 9, 29):
            qty = f"{Decimal(qty) * Decimal('1.6'):.1f}"
        rows.append([code, name, day.strftime("%d/%m/%Y"), qty, unit])
    daily_file("f02_ban_hang_bo_sung.csv", rows, [11, "DR-02"])

    header = ["Số HĐ", "Dòng", "Thời gian", "Mã hàng", "Tên hàng", "SL", "ĐVT", "Đơn giá", "Trạng thái"]
    transactions, totals = [], []
    keys = [(date(2026, 9, 29), PRODUCTS[2])] + [(date(2026, 9, 30) + timedelta(days=i), p) for i in range(7) for p in PRODUCTS]
    pending = defaultdict(list)
    for day, (code, name, unit) in keys:
        for qty in transaction_parts(rng, demand(code, day), unit):
            pending[day].append([code, name, qty, unit, PRICES[code], "Hoàn thành"])
    completed = [(day, row) for day, rows in pending.items() for row in rows]
    # Counts target 3% cancelled and 1.5% returned after adding excluded lines.
    final_count = len(completed) / 0.955
    for status, ratio in [("Đã hủy", 0.03), ("Trả hàng", 0.015)]:
        for _ in range(max(1, round(final_count * ratio))):
            day, row = rng.choice(completed)
            pending[day].append(row[:-1] + [status])
    invoice = 0
    for day, rows in sorted(pending.items()):
        rng.shuffle(rows)
        while rows:
            first = rows.pop()
            basket = [first]
            for _ in range(rng.randint(0, 2)):
                match = next((i for i, row in enumerate(rows)
                              if row[-1] == first[-1] and row[0] not in {r[0] for r in basket}), None)
                if match is not None:
                    basket.append(rows.pop(match))
            invoice += 1
            hour = rng.choices(range(6, 21), weights=[1, 3, 3, 1, 1, 1, 1, 1, 1, 1, 3, 3, 3, 1, 1])[0]
            clock = f"{hour:02d}:{rng.randrange(60):02d}:{rng.randrange(60):02d}"
            if day == date(2026, 9, 29) and invoice <= 2:
                clock = "00:00:01" if invoice == 1 else "23:59:59"
            for line, row in enumerate(basket, 1):
                transactions.append([f"HD{invoice:04d}", line, f"{day.isoformat()} {clock}"] + row)
    transactions.sort(key=lambda row: (row[2], row[0], row[1]))
    for day, (code, _, unit) in keys:
        matching = [r for r in transactions if r[3] == code and r[2][:10] == day.isoformat()]
        counts = [sum(r[-1] == status for r in matching) for status in ("Hoàn thành", "Đã hủy", "Trả hàng")]
        totals.append([code, day.isoformat(), demand(code, day), unit] + counts)
    filename = "f03_giao_dich_pos.csv"
    write_csv(out / filename, header, transactions)
    register(filename, [sheet_metadata(None, 0, len(transactions), "sales_transaction", "transaction_line", "iso", header,
        ["transaction_id", "line_id", "occurred_at", "product_code", "product_name", "quantity", "unit", "unit_price", "status"],
        [3, "DR-01", "QT-01", "QT-02"], warnings=["return_lines_excluded"])])
    write_csv(out / F03_TOTAL, ["product_code", "business_date", "quantity_sold", "unit", "completed_lines", "cancelled_lines", "return_lines"], sorted(totals))

    header = ["Mã hàng", "Thời điểm kiểm kê", "Tồn cuối", "ĐVT"]
    rows = [[code, f"2026-09-{day} 20:00:00", stock(rng, code, date(2026, 9, day), unit), unit] for day in (27, 28, 29) for code, _, unit in PRODUCTS]
    filename = "f04_kiem_ke.csv"
    write_csv(out / filename, header, rows)
    register(filename, [sheet_metadata(None, 0, 18, "inventory_snapshot", "product_observation", "iso", header,
        ["product_code", "observed_at", "on_hand_qty", "unit"], [6, 12])])
    purchases = []
    for i in range(20):
        code, _, unit = PRODUCTS[i % 6]
        qty = rounded(float(demand(code, date(2026, 9, i + 1))) * rng.uniform(1.05, 1.45), unit)
        cost = round(PRICES[code] * rng.uniform(0.65, 0.75) / 100) * 100
        supplier = ["Vườn Bình Minh (mô phỏng)", "Thực phẩm An Hòa (mô phỏng)", "Nông trại Mây Xanh (mô phỏng)"][i % 3]
        purchases.append([f"PN{i // 2 + 1:03d}", i % 2 + 1, f"2026-09-{i + 1:02d}", code, qty, cost, unit, supplier])
    purchase_targets = ["document_id", "line_id", "received_date", "product_code", "quantity", "unit_cost", "unit", "supplier_name"]
    filename = "f05_nhap_hang.csv"
    write_csv(out / filename, PURCHASE, purchases)
    register(filename, [sheet_metadata(None, 0, 20, "purchase_line", "document_line", "iso", PURCHASE, purchase_targets, [3])])

    sales_header = ["SKU", "Date", "Qty sold", "UoM"]
    sales_rows = [[code, date(2026, 10, 7) + timedelta(days=i), Decimal(demand(code, date(2026, 10, 7) + timedelta(days=i))), unit]
                  for i in range(7) for code, _, unit in PRODUCTS]
    stock_header = ["SKU", "Counted at", "On hand", "UoM"]
    stock_rows = [[code, datetime(2026, 10, 13, 21), Decimal(stock(rng, code, date(2026, 10, 13), unit)), unit] for code, _, unit in PRODUCTS]
    master_header = ["Mã", "Tên", "ĐVT", "Nhóm"]
    master_rows = [[code, name, unit, "Mô phỏng"] for code, name, unit in PRODUCTS + [("05005", "Hành lá", "bó")]]
    errors = [
        ["01001", date(2026, 10, 14), ("SUM(1,2)",), "kg"],
        ["01001", date(2026, 10, 15), Decimal("-1.0"), "kg"],
        ["09999", date(2026, 10, 16), Decimal("1.0"), "kg"],
        ["01001", "31/02/2026", Decimal("1.0"), "kg"],
        ["01001", date(2026, 10, 18), Decimal("1.0"), "thùng"],
        ["01001", date(2026, 10, 19), "mười", "kg"],
    ]
    sheets = [("BanHang", [sales_header] + sales_rows), ("TonKho", [stock_header] + stock_rows),
              ("DanhMuc", [master_header] + master_rows), ("Loi", [sales_header] + errors), ("Nhap_cu", [PURCHASE] + purchases[:3])]
    critical = [dict(row=row, column=column, code=code) for row, column, code in [
        (2, "C", "formula_without_value"), (3, "C", "negative_quantity"), (4, "A", "unknown_product"),
        (5, "B", "invalid_date"), (6, "D", "unit_conflict"), (7, "C", "invalid_number")]]
    filename = "f06_so_cua_hang.xlsx"
    write_workbook(out / filename, sheets)
    sales_targets = ["product_code", "business_date", "quantity_sold", "unit"]
    register(filename, [
        sheet_metadata("BanHang", 0, 42, "sales_daily", "product_day", "excel_serial", sales_header, sales_targets, [2, 4, 10, "DR-08"]),
        sheet_metadata("TonKho", 1, 6, "inventory_snapshot", "product_observation", "excel_serial", stock_header, ["product_code", "observed_at", "on_hand_qty", "unit"], [4]),
        sheet_metadata("DanhMuc", 2, 7, "product_master", "product", "iso", master_header, ["product_code", "product_name", "unit", "category"], [10]),
        sheet_metadata("Loi", 3, 6, "sales_daily", "product_day", "excel_serial", sales_header, sales_targets, [10], critical=critical),
        sheet_metadata("Nhap_cu", 4, 3, "purchase_line", "document_line", "iso", PURCHASE, purchase_targets, [4], hidden=True, confirmation=True),
    ])

    header = ["Mã", "Ngày", "SL xuất", "Đơn giá", "ĐVT"]
    rows = [[code, f"2026-10-{day}", demand(code, date(2026, 10, day)), PRICES[code], unit] for day in (14, 15, 16) for code, _, unit in PRODUCTS]
    filename = "f07_cot_mo_ho.csv"
    write_csv(out / filename, header, rows)
    ambiguous = sheet_metadata(None, 0, 18, None, None, "iso", header, ["product_code", None, None, None, "unit"], [7], confirmation=True)
    for column, candidates in zip(ambiguous["columns"][1:4], [["business_date", "received_date"], ["quantity_sold", "quantity"], ["unit_price", "unit_cost"]], strict=True):
        column["candidates"] = candidates
    register(filename, [ambiguous])
    filename = "f08_hong.xlsx"
    (out / filename).write_bytes((out / "f06_so_cua_hang.xlsx").read_bytes()[:200])
    register(filename, [], rejected=True)
    rows = [[code, name, f"{day:02d}/04/2026", demand(code, date(2026, 4, day)), unit] for day in range(1, 13) for code, name, unit in PRODUCTS]
    daily_file("f09_ngay_mo_ho.csv", rows, [13, "QT-07"], ambiguous=True)

    def scenario(active, cutoff, conflicts=(), inserted=None, incomplete=False):
        value = dict(active=active, cutoff=cutoff, target_date=(date.fromisoformat(cutoff) + timedelta(days=1)).isoformat(),
                     conflicts=[dict(product=code, business_date=day) for code, day in sorted(conflicts)],
                     lock_reasons=["unresolved_conflict"] if conflicts else [], ml_enabled=not bool(conflicts),
                     warnings=["incomplete_cutoff"] if incomplete else [])
        if inserted is not None:
            value["inserted"] = inserted
        return value

    c2 = [("02002", "2026-09-29"), ("03003", "2026-09-28")]
    c3 = [("01001", "2026-09-29")]
    scenarios = {
        "S1": scenario(360, "2026-09-29"),
        "S2": scenario(368, "2026-09-29", c2, 8, True),
        "S3": scenario(402, "2026-10-06", c3, 42),
        "S4": scenario(408, "2026-10-06", c2 + c3 + [("00123", "2026-09-30"), ("01001", "2026-09-30")], 40),
        "S5": dict(second_status="duplicate_source", active=360),
        "S6": dict(observations=18, query_at="2026-09-29 23:00:00", selected_observed_at="2026-09-29 20:00:00", purchase_quantity="unavailable"),
        "S7": dict(sheet_count=5, hidden_skipped=["Nhap_cu"], critical=critical, other_sheets_critical=0, conditional_dependency="Accept DanhMuc before BanHang/TonKho if they use 05005"),
        "S8": dict(status="needs_confirmation", active=0, confirm=["source_type", "SL xuất"]),
        "S9": dict(status="file_rejected", reject_reason="corrupt_workbook", other_files_unaffected=True),
        "S10": dict(date_format="ambiguous", needs_confirmation=True, confirmed_date_format="dd/mm/yyyy", history_days=12, demand_forecast="limited", reason="short_history"),
    }
    scenarios["S2"]["after_keep_existing"] = scenario(368, "2026-09-29", incomplete=True)
    scenarios["S3"].update(aggregate_keys=43, warnings=["return_lines_excluded"])
    scenarios["S3"]["after_keep_existing"] = scenario(402, "2026-10-06")
    expected = dict(fixture_version="1", store_timezone="Asia/Ho_Chi_Minh", files=files, scenarios=scenarios)
    # Also hash the derived CSV; expected.json cannot contain its own digest.
    files.append(dict(file=F03_TOTAL, sha256=hashlib.sha256((out / F03_TOTAL).read_bytes()).hexdigest(), format="csv", encoding="utf-8", split="tune", expected_status="inspectable", sheets=[
        sheet_metadata(None, 0, 43, "sales_daily", "product_day", "iso",
                       ["product_code", "business_date", "quantity_sold", "unit", "completed_lines", "cancelled_lines", "return_lines"],
                       daily_targets[:1] + ["business_date", "quantity_sold", "unit", None, None, None], [3, "QT-01", "QT-02"]) ]))
    (out / "expected.json").write_text(json.dumps(expected, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1] / "tests/fixtures/mvp_plus")
    generate(parser.parse_args().out)
