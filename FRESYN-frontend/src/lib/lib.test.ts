import { describe, expect, it } from "vitest";
import { parseCost, parseCostPair, sameCosts } from "./costs";
import { validateCsvFile } from "./file";
import { sameScope, scopeKey } from "./scope";
import { formatCost, formatDate, formatNumber, formatPercent, formatQuantity, formatShare } from "./format";

describe("định dạng số và đơn vị", () => {
  it("phân biệt null với số 0", () => {
    expect(formatNumber(null)).toBe("—");
    expect(formatNumber(0)).toBe("0");
    expect(formatQuantity(0, "kg")).toBe("0 kg");
    expect(formatQuantity(null, "kg")).toBe("—");
  });

  it("giữ phần lẻ và dùng dấu phẩy thập phân", () => {
    expect(formatQuantity(36.5, "bó")).toBe("36,5 bó");
    expect(formatQuantity(1234.000001, "kg")).toBe("1.234,000001 kg");
  });

  it("hiển thị normalized là đơn vị chuẩn hóa và không gắn đồng cho chi phí", () => {
    expect(formatQuantity(2.5, "normalized")).toBe("2,5 đơn vị chuẩn hóa");
    expect(formatCost(3, "normalized")).toBe("3");
    expect(formatCost(6000, "kg")).toBe("6.000 đ");
  });

  it("định dạng ngày không lệch múi giờ và phần trăm", () => {
    expect(formatDate("2026-11-01")).toBe("01/11/2026");
    expect(formatDate("2026-11-01T23:30:00Z")).toBe("01/11/2026");
    expect(formatDate(null)).toBe("—");
    expect(formatPercent(0.75)).toBe("75%");
  });
});

describe("kiểm tra chi phí", () => {
  it("nhận số dương, kể cả dấu phẩy thập phân", () => {
    expect(parseCost("2000")).toEqual({ ok: true, value: 2000 });
    expect(parseCost(" 1,5 ")).toEqual({ ok: true, value: 1.5 });
    expect(parseCost("0.25")).toEqual({ ok: true, value: 0.25 });
  });

  it("ô trống chưa hợp lệ nhưng chưa báo lỗi", () => {
    expect(parseCost("")).toEqual({ ok: false, error: null });
  });

  it("từ chối số 0, số âm, chữ, ký hiệu khoa học và dấu ngăn nghìn", () => {
    for (const raw of ["0", "0,0", "-5", "abc", "1e3", "6.000", "1.234.567", "Infinity"]) {
      const result = parseCost(raw);
      expect(result.ok, raw).toBe(false);
      expect(result.ok === false && result.error, raw).toBeTruthy();
    }
  });

  it("chỉ trả cặp chi phí khi cả hai ô hợp lệ", () => {
    expect(parseCostPair("2000", "6000")).toEqual({ c_d: 2000, c_t: 6000 });
    expect(parseCostPair("2000", "")).toBeNull();
    expect(parseCostPair("0", "6000")).toBeNull();
  });

  it("so sánh hai cặp chi phí", () => {
    expect(sameCosts({ c_d: 1, c_t: 3 }, { c_d: 1, c_t: 3 })).toBe(true);
    expect(sameCosts({ c_d: 1, c_t: 3 }, { c_d: 1, c_t: 4 })).toBe(false);
    expect(sameCosts(null, { c_d: 1, c_t: 3 })).toBe(false);
  });
});

describe("kiểm tra tệp trước khi gửi", () => {
  it("nhận tệp .csv trong giới hạn 20 MiB", () => {
    expect(validateCsvFile({ name: "ban-hang.CSV", size: 20 * 1024 * 1024 })).toBeNull();
  });

  it("từ chối sai đuôi, tệp rỗng và tệp quá lớn", () => {
    expect(validateCsvFile({ name: "ban-hang.xlsx", size: 10 })).toMatch(/\.csv/);
    expect(validateCsvFile({ name: "a.csv", size: 0 })).toMatch(/rỗng/);
    expect(validateCsvFile({ name: "a.csv", size: 20 * 1024 * 1024 + 1 })).toMatch(/vượt giới hạn 20 MB/);
  });
});

describe("đối chiếu dataset/run", () => {
  it("chỉ coi là cùng lượt khi cả dataset và run khớp", () => {
    const scope = { datasetId: 1, runId: 7 };
    expect(sameScope(scope, { dataset_id: 1, run_id: 7 })).toBe(true);
    expect(sameScope(scope, { dataset_id: 1, run_id: 8 })).toBe(false);
    expect(sameScope(scope, { dataset_id: 2, run_id: 7 })).toBe(false);
  });

  it("khóa truy vấn chứa dataset, run và các phần còn lại", () => {
    expect(scopeKey({ datasetId: 1, runId: 7 }, "recommendation", 4, 1000, 3000)).toEqual([
      "results", 1, 7, "recommendation", 4, 1000, 3000,
    ]);
  });
});

describe("tỷ lệ trong câu giải thích", () => {
  it("không làm tròn thành 0% hoặc 100% khi chưa tới", () => {
    expect(formatShare(0.75)).toBe("khoảng 75%");
    expect(formatShare(2 / 3)).toBe("khoảng 66,7%");
    expect(formatShare(0.99967)).toBe("hơn 99,9%");
    expect(formatShare(0.0002)).toBe("dưới 0,1%");
    expect(formatShare(1)).toBe("khoảng 100%");
  });
});
