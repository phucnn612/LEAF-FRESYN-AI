import { describe, expect, it } from "vitest";
import { pickCostTargets } from "./costs";

const costs = { c_d: 1, c_t: 3 };
const items = [
  { product_id: 1, unit: "kg", costs: null, result_status: "available" },
  { product_id: 2, unit: "kg", costs, result_status: "available" },
  { product_id: 3, unit: "bó", costs: null, result_status: "fallback" },
  { product_id: 4, unit: "kg", costs: null, result_status: "unavailable" },
  { product_id: 5, unit: "kg", costs: null, result_status: "fallback" },
];

describe("pickCostTargets", () => {
  it("defaults to products of that unit that have a forecast and no costs yet", () => {
    expect(pickCostTargets(items, "kg", false).map((i) => i.product_id)).toEqual([1, 5]);
  });

  it("never mixes units, even when overwriting", () => {
    expect(pickCostTargets(items, "bó", true).map((i) => i.product_id)).toEqual([3]);
  });

  it("overwrite also takes products that already have costs, but still not those without a forecast", () => {
    expect(pickCostTargets(items, "kg", true).map((i) => i.product_id)).toEqual([1, 2, 5]);
  });

  it("returns nothing for an unknown unit", () => {
    expect(pickCostTargets(items, "túi", true)).toEqual([]);
  });
});
