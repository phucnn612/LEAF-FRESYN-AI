import { describe, expect, it } from "vitest";
import type { StoreRecommendationItem, StoreRecommendations } from "../api";
import { buildOrderCsv, orderCsvFileName } from "./orderCsv";
import { normalize } from "./text";

function item(overrides: Partial<StoreRecommendationItem>): StoreRecommendationItem {
  return {
    product_id: 1, product_code: "A", name: "Hàng A", unit: "kg", costs: { c_d: 2000, c_t: 6000 }, alpha: 0.75,
    recommended_qty: 40, method: "lightgbm_quantile", result_status: "available", warnings: [], ...overrides,
  };
}

function order(items: StoreRecommendationItem[]): StoreRecommendations {
  return {
    dataset_id: 1, run_id: 7, target_date: "2026-11-01", items,
    assumptions: { carryover_stock: "not_applied", pack_rounding: "not_applied", delivery: "before_opening" },
  };
}

describe("buildOrderCsv", () => {
  it("starts with a BOM and writes one CRLF row per product that has a quantity", () => {
    const csv = buildOrderCsv(order([item({}), item({ product_id: 2, product_code: "B", name: null, recommended_qty: 1.5, costs: { c_d: 1.5, c_t: 3 } })]));
    expect(csv.charCodeAt(0)).toBe(0xfeff);
    expect(csv.slice(1)).toBe(
      "product_code,product_name,recommended_qty,unit,target_date,c_d,c_t,method\r\n" +
        "A,Hàng A,40,kg,2026-11-01,2000,6000,lightgbm_quantile\r\n" +
        "B,,1.5,kg,2026-11-01,1.5,3,lightgbm_quantile\r\n",
    );
  });

  it("trims floating-point noise to six decimals like the screen, without touching exact values", () => {
    const csv = buildOrderCsv(order([
      item({ product_code: "NOISE", recommended_qty: 8.484193999999999, costs: { c_d: 0.1234, c_t: 2.5 } }),
      item({ product_code: "EXACT", recommended_qty: 1.587539, costs: { c_d: 1, c_t: 3 } }),
    ]));
    expect(csv).toContain("NOISE,Hàng A,8.484194,kg,2026-11-01,0.1234,2.5,");
    expect(csv).toContain("EXACT,Hàng A,1.587539,kg,2026-11-01,1,3,");
    expect(csv).not.toContain("99999");
  });

  it("leaves out products without a quantity instead of writing zeros", () => {
    const csv = buildOrderCsv(order([
      item({ product_code: "NOCOST", costs: null, alpha: null, recommended_qty: null }),
      item({ product_code: "NODATA", result_status: "unavailable", costs: null, alpha: null, recommended_qty: null, method: null }),
      item({ product_code: "ZERO", recommended_qty: 0 }),
    ]));
    expect(csv).not.toContain("NOCOST");
    expect(csv).not.toContain("NODATA");
    expect(csv).toContain("ZERO,Hàng A,0,");
  });

  it("quotes commas, quotes and line breaks", () => {
    const csv = buildOrderCsv(order([item({ name: 'Rau, "sạch"\nloại 1' })]));
    expect(csv).toContain('A,"Rau, ""sạch""\nloại 1",40,');
  });

  it("defuses spreadsheet formulas in text cells", () => {
    const csv = buildOrderCsv(order([
      item({ product_code: "=1+1", name: "+SUM(A1)" }),
      item({ product_code: "B", name: "-2", unit: "@x" }),
    ]));
    expect(csv).toContain("'=1+1,'+SUM(A1),40,");
    expect(csv).toContain("B,'-2,40,'@x,");
  });

  it("also defuses formulas hidden behind leading whitespace or line breaks", () => {
    const csv = buildOrderCsv(order([
      item({ product_code: "A", name: "\n=1+1" }),
      item({ product_code: "B", name: " =1+1" }),
      item({ product_code: "C", name: " an toàn" }),
    ]));
    expect(csv).toContain('A,"\'\n=1+1",40,');
    expect(csv).toContain("B,' =1+1,40,");
    expect(csv).toContain("C, an toàn,40,");
  });

  it("keeps the raw unit code and writes only a header for an empty order", () => {
    expect(buildOrderCsv(order([item({ unit: "normalized" })]))).toContain(",40,normalized,");
    expect(buildOrderCsv(order([]))).toBe("﻿product_code,product_name,recommended_qty,unit,target_date,c_d,c_t,method\r\n");
  });
});

describe("orderCsvFileName", () => {
  it("is named after the target date", () => {
    expect(orderCsvFileName("2026-11-01")).toBe("don-nhap-2026-11-01.csv");
  });
});

describe("normalize", () => {
  it("ignores case and Vietnamese diacritics, including đ", () => {
    expect(normalize("Cà Chua Đà Lạt")).toBe("ca chua da lat");
    expect(normalize("ca chua")).toBe(normalize("CÀ CHUA"));
  });
});
