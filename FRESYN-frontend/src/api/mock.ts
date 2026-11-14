// Dữ liệu giả cho Phase 8a (VITE_USE_FIXTURES=true). Hình dạng khớp openapi.json.
// Các phép tính ở đây chỉ để mô phỏng phản hồi; ứng dụng thật không tính số nghiệp vụ ở frontend.
import { ApiError } from "./errors";
import type { RequestOptions } from "./client";
import type {
  Costs,
  DatasetAccepted,
  DatasetStatus,
  DemandDay,
  ProductCosts,
  ProductDemand,
  ProductList,
  ProductRecommendation,
  ProductStockouts,
  ProductSummary,
  Quantile,
  RunStatus,
  StoreRecommendations,
} from "./types";

/** Kịch bản chung chọn bằng `?scenario=` trên URL: `empty` (chưa có dữ liệu) hoặc `error` (mọi lệnh gọi lỗi). */
export type Scenario = "success" | "empty" | "error";
/** Kết quả của lần tải tệp, chọn bằng `?upload=` trên URL. Mặc định là thành công. */
export type UploadOutcome = "ok" | "csv_invalid" | "file_rejected" | "run_failed" | "busy" | "network";

function param(name: string): string | null {
  return new URLSearchParams(globalThis.location?.search ?? "").get(name);
}

function currentScenario(): Scenario {
  const value = param("scenario");
  return value === "empty" || value === "error" ? value : "success";
}

function uploadOutcome(): UploadOutcome {
  const value = param("upload");
  const known = ["csv_invalid", "file_rejected", "run_failed", "busy", "network"] as const;
  return known.find((k) => k === value) ?? "ok";
}

// Với ?scenario=empty, cửa hàng chưa có dữ liệu cho tới khi một lượt tải lên thành công.
let published = false;
/** Cặp dataset/run đang được công bố. Lượt tải lên thành công thay cặp này, như Backend thật. */
const live = { datasetId: 1, runId: 7 };
function hasData(scenario: Scenario): boolean {
  return scenario !== "empty" || published;
}

// Lượt xử lý giả: mỗi lần hỏi trạng thái tiến thêm một bước.
let mismatchServed = false;
const RUN_STEPS = ["recovery", "features", "backtest", "forecast", "validate"];
const runs = new Map<number, { polls: number; fails: boolean; datasetId: number }>();
let nextRunId = 8;

function runStatus(runId: number): RunStatus {
  const run = runs.get(runId);
  if (!run) return activeDataset().run;
  const polls = run.polls++;
  const started_at = "2026-11-12T08:00:02Z";
  if (polls === 0) return { run_id: runId, status: "queued", step: null, started_at: null, finished_at: null, error: null };
  if (run.fails && polls >= 3)
    return { run_id: runId, status: "failed", step: "backtest", started_at, finished_at: "2026-11-12T08:00:20Z", error: "process_interrupted" };
  if (polls <= RUN_STEPS.length)
    return { run_id: runId, status: "running", step: RUN_STEPS[polls - 1], started_at, finished_at: null, error: null };
  published = true;
  live.datasetId = run.datasetId;
  live.runId = runId;
  return { run_id: runId, status: "succeeded", step: "validate", started_at, finished_at: "2026-11-12T08:01:10Z", error: null };
}

function startRun(fails: boolean, datasetId: number): number {
  const runId = nextRunId++;
  runs.set(runId, { polls: 0, fails, datasetId });
  return runId;
}

function upload(): DatasetAccepted {
  switch (uploadOutcome()) {
    case "network":
      throw new ApiError(0, { code: "network_error", message: "Không kết nối được tới máy chủ. Kiểm tra Backend đang chạy rồi thử lại." });
    case "busy":
      throw new ApiError(409, { code: "run_in_progress", message: "Cửa hàng đang có một lượt chờ hoặc đang xử lý." });
    case "file_rejected":
      throw new ApiError(400, { code: "file_rejected", message: "Tệp CSV bị từ chối.", details: { reason: "invalid_encoding" } });
    case "csv_invalid": {
      const codes = ["invalid_date", "invalid_quantity", "duplicate_product_date", "inconsistent_unit", "invalid_stockout"];
      const columns = ["date", "sale_qty", "date", "quantity_unit", "hour_stockout_07"];
      const details = Array.from({ length: 100 }, (_, i) => ({ row: 2 + i * 3, column: columns[i % 5], code: codes[i % 5] }));
      details.unshift({ row: 1, column: "product_code", code: "missing_column" });
      details.pop();
      throw new ApiError(422, { code: "csv_invalid", message: "Tệp CSV có dữ liệu không hợp lệ.", details, total_errors: 137 });
    }
    case "run_failed":
      return { dataset_id: DATASET_ID + 1, run_id: startRun(true, DATASET_ID + 1), status: "queued", summary: SUMMARY };
    default:
      return { dataset_id: DATASET_ID + 1, run_id: startRun(false, DATASET_ID + 1), status: "queued", summary: SUMMARY };
  }
}

const DATASET_ID = 1;
const DATE_MIN = "2026-08-01";
const DATE_MAX = "2026-10-31";
const TARGET_DATE = "2026-11-01";

const SUMMARY = { rows: 4140, products: 5, date_min: DATE_MIN, date_max: DATE_MAX };

const PRODUCTS: ProductSummary[] = [
  { product_id: 1, product_code: "CA-CHUA", name: "Cà chua", unit: "kg", observed_days: 92,
    date_min: DATE_MIN, date_max: DATE_MAX, result_status: "available", warnings: [] },
  { product_id: 2, product_code: "RAU-MUONG", name: "Rau muống", unit: "bó", observed_days: 14,
    date_min: "2026-10-18", date_max: DATE_MAX, result_status: "fallback",
    warnings: ["short_history"] },
  { product_id: 3, product_code: "NAM-ROM", name: "Nấm rơm", unit: "kg", observed_days: 5,
    date_min: "2026-10-27", date_max: DATE_MAX, result_status: "unavailable",
    warnings: ["short_history", "insufficient_forecast_data"] },
  { product_id: 4, product_code: "DUA-LEO", name: "Dưa leo", unit: "kg", observed_days: 92,
    date_min: DATE_MIN, date_max: DATE_MAX, result_status: "available", warnings: ["missing_stockout_signal"] },
  // Không có tên: giao diện hiển thị mã. Đơn vị `normalized` hiển thị là "đơn vị chuẩn hóa".
  { product_id: 5, product_code: "SKU-0005", name: null, unit: "normalized", observed_days: 92,
    date_min: DATE_MIN, date_max: DATE_MAX, result_status: "available", warnings: [] },
];

// Chi phí đã lưu: sản phẩm 4 và 5 chưa có (trạng thái "thiếu chi phí"). Giữ trong sessionStorage để
// thử được "lưu rồi tải lại trang"; đóng tab là về mặc định.
const COSTS_STORAGE_KEY = "fresyn-mock-costs";
function loadSavedCosts(): Map<number, Costs> {
  try {
    const raw = globalThis.sessionStorage?.getItem(COSTS_STORAGE_KEY);
    if (raw) return new Map(JSON.parse(raw) as [number, Costs][]);
  } catch {
    // Không đọc được bộ nhớ phiên: dùng mặc định.
  }
  return new Map<number, Costs>([
    [1, { c_d: 2000, c_t: 6000 }],
    [2, { c_d: 1500, c_t: 3000 }],
  ]);
}
const savedCosts = loadSavedCosts();
function persistSavedCosts() {
  try {
    globalThis.sessionStorage?.setItem(COSTS_STORAGE_KEY, JSON.stringify([...savedCosts]));
  } catch {
    // Bỏ qua: dữ liệu giả vẫn dùng được trong bộ nhớ.
  }
}

const QUANTILES: Quantile[] = [
  { level: 0.1, value: 29.5 }, { level: 0.25, value: 33 }, { level: 0.5, value: 36.5 },
  { level: 0.75, value: 40 }, { level: 0.9, value: 45.5 },
];

function notFound(what: string): ApiError {
  return new ApiError(404, { code: "not_found", message: `Không tìm thấy ${what}.` });
}

function findProduct(id: number): ProductSummary {
  const product = PRODUCTS.find((p) => p.product_id === id);
  if (!product) throw notFound("mặt hàng");
  return product;
}

function activeDataset(): DatasetStatus {
  return {
    dataset_id: live.datasetId, file_name: "ban-hang-mau.csv", uploaded_at: "2026-11-01T07:30:00Z",
    is_active: true, active_run_id: live.runId, summary: SUMMARY,
    run: { run_id: live.runId, status: "succeeded", step: null, started_at: "2026-11-01T07:30:02Z",
      finished_at: "2026-11-01T07:31:10Z", error: null },
  };
}

function demandFor(productId: number): ProductDemand {
  const product = findProduct(productId);
  // Đủ dài để thử bộ chọn 30/90 ngày/Tất cả. Mặt hàng 5 (thiếu cờ giờ): mọi ngày đều chưa biết.
  const noSignal = productId === 5;
  const days: DemandDay[] = Array.from({ length: product.observed_days }, (_, i) => {
    const date = new Date(Date.UTC(2026, 9, 31 - i)).toISOString().slice(0, 10);
    const observed = 30 + ((i * 7) % 11);
    if (noSignal || i % 9 === 4) // ngày thiếu cờ giờ: chưa biết, không phải 0
      return { date, observed_qty: observed, recovered_qty: null, stockout_hours: null, is_censored: null, method: null };
    const censored = i % 5 === 0;
    return { date, observed_qty: observed, recovered_qty: censored ? observed + 6.5 : observed,
      stockout_hours: censored ? 3 : 0, is_censored: censored, method: censored ? "recovered" : "observed" };
  }).reverse();
  return { dataset_id: live.datasetId, run_id: live.runId, product_id: productId, unit: product.unit, days };
}

function stockoutsFor(productId: number): ProductStockouts {
  findProduct(productId);
  const row = (i: number) => {
    // Giờ không có lần ghi nhận nào (và cả mặt hàng 5): tỷ lệ null, không phải 0%.
    if (productId === 5 || i === 15)
      return { known_count: 0, stockout_count: 0, unknown_count: 60, stockout_rate: null };
    const known = 60, stockout = (i * 3) % 14;
    return { known_count: known, stockout_count: stockout, unknown_count: i % 4 === 0 ? 2 : 0,
      stockout_rate: stockout / known };
  };
  return {
    dataset_id: live.datasetId, run_id: live.runId, product_id: productId, timezone: "Asia/Ho_Chi_Minh",
    by_hour: Array.from({ length: 17 }, (_, i) => ({ hour: 6 + i, ...row(i) })),
    by_weekday: Array.from({ length: 7 }, (_, i) => ({ weekday: i, ...row(i + 2) })),
  };
}

function recommendationFor(productId: number, costs: Costs | null): ProductRecommendation {
  const product = findProduct(productId);
  const base = {
    dataset_id: live.datasetId, run_id: live.runId, product_id: productId, unit: product.unit,
    target_date: TARGET_DATE, method: product.result_status === "fallback" ? "fallback_baseline" : "lightgbm_quantile",
    result_status: product.result_status, warnings: product.warnings,
    assumptions: { carryover_stock: "not_applied", pack_rounding: "not_applied", delivery: "before_opening" },
  } as const;
  if (product.result_status === "unavailable")
    return { ...base, method: null, costs, alpha: null, recommended_qty: null, quantiles: [] };
  if (!costs) return { ...base, costs: null, alpha: null, recommended_qty: null, quantiles: QUANTILES };
  const alpha = costs.c_t / (costs.c_t + costs.c_d);
  const nearest = QUANTILES.reduce((a, b) => (Math.abs(b.level - alpha) < Math.abs(a.level - alpha) ? b : a));
  return { ...base, costs, alpha, recommended_qty: nearest.value, quantiles: QUANTILES };
}

/** Đơn nhập giả: mỗi dòng lấy từ đúng kết quả của mặt hàng đó (chi phí đã lưu). */
function storeRecommendations(): StoreRecommendations {
  const items = PRODUCTS.map((product) => {
    const rec = recommendationFor(product.product_id, savedCosts.get(product.product_id) ?? null);
    return {
      product_id: product.product_id, product_code: product.product_code, name: product.name, unit: product.unit,
      costs: rec.costs, alpha: rec.alpha, recommended_qty: rec.recommended_qty, method: rec.method,
      result_status: rec.result_status, warnings: rec.warnings,
    };
  });
  return {
    dataset_id: live.datasetId, run_id: live.runId, target_date: TARGET_DATE, items,
    assumptions: { carryover_stock: "not_applied", pack_rounding: "not_applied", delivery: "before_opening" },
  };
}

function costsOf(productId: number): ProductCosts {
  const product = findProduct(productId);
  const costs = savedCosts.get(productId) ?? null;
  return { product_id: productId, unit: product.unit, costs, updated_at: costs ? "2026-11-01T08:00:00Z" : null };
}

function isPositiveFinite(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value) && value > 0;
}

export async function mockRequest<T>(path: string, options: RequestOptions): Promise<T> {
  // Đủ lâu để thấy trạng thái đang tải. ?jitter=1: trễ ngẫu nhiên để phản hồi về không theo thứ tự gửi.
  const delay = param("jitter") === "1" ? 100 + Math.random() * 900 : 250;
  await new Promise((resolve) => setTimeout(resolve, delay));
  options.signal?.throwIfAborted();
  const scenario = currentScenario();
  const method = options.method ?? "GET";

  if (scenario === "error")
    throw new ApiError(500, { code: "internal_error", message: "Máy chủ gặp lỗi. Thử lại sau." });

  const result = route(method, path, options, scenario);
  return result as T;
}

function route(method: string, path: string, options: RequestOptions, scenario: Scenario): unknown {
  if (method === "GET" && path === "/datasets/active") {
    if (!hasData(scenario)) throw new ApiError(404, { code: "not_found", message: "Cửa hàng chưa có bộ dữ liệu nào." });
    return activeDataset();
  }
  if (method === "POST" && path === "/datasets") return upload();
  if (method === "GET" && /^\/datasets\/\d+$/.test(path)) return activeDataset();
  const runMatch = /^\/datasets\/(\d+)\/runs\/(\d+)$/.exec(path);
  if (method === "GET" && runMatch) return runStatus(Number(runMatch[2]));
  const retryMatch = /^\/datasets\/(\d+)\/runs$/.exec(path);
  if (method === "POST" && retryMatch) // chạy lại luôn thành công, để xem được cả hai nhánh
    return { dataset_id: Number(retryMatch[1]), run_id: startRun(false, Number(retryMatch[1])), status: "queued" };

  if (method === "GET" && path === "/products") {
    if (!hasData(scenario)) throw notFound("bộ dữ liệu đang dùng");
    const list: ProductList = { dataset_id: live.datasetId, run_id: live.runId, products: PRODUCTS };
    return list;
  }

  if (method === "GET" && path === "/recommendations") {
    if (!hasData(scenario)) throw notFound("bộ dữ liệu đang dùng");
    return storeRecommendations();
  }

  const match = /^\/products\/(\d+)\/(demand|stockouts|costs|recommendation)$/.exec(path);
  if (match) {
    if (!hasData(scenario)) throw notFound("bộ dữ liệu đang dùng");
    const productId = Number(match[1]);
    switch (`${method} ${match[2]}`) {
      case "GET demand": return demandFor(productId);
      case "GET stockouts": return stockoutsFor(productId);
      case "GET costs": return costsOf(productId);
      case "GET recommendation": {
        if (param("mismatch") === "1" && !mismatchServed) {
          mismatchServed = true;
          return { ...recommendationFor(productId, savedCosts.get(productId) ?? null), run_id: live.runId - 1 };
        }
        const { c_d, c_t } = options.query ?? {};
        if (c_d === undefined && c_t === undefined) return recommendationFor(productId, savedCosts.get(productId) ?? null);
        if (param("preview") === "error")
          throw new ApiError(500, { code: "internal_error", message: "Máy chủ gặp lỗi. Thử lại sau." });
        const preview = { c_d: Number(c_d), c_t: Number(c_t) };
        if (!isPositiveFinite(preview.c_d) || !isPositiveFinite(preview.c_t)) throw invalidCost();
        return recommendationFor(productId, preview);
      }
      case "PUT costs": {
        const body = options.json as Costs;
        if (!isPositiveFinite(body?.c_d) || !isPositiveFinite(body?.c_t)) throw invalidCost();
        findProduct(productId);
        if (param("save") === "error")
          throw new ApiError(500, { code: "internal_error", message: "Máy chủ gặp lỗi. Thử lại sau." });
        savedCosts.set(productId, { c_d: body.c_d, c_t: body.c_t });
        persistSavedCosts();
        return costsOf(productId);
      }
    }
  }
  throw notFound("đường dẫn");
}

function invalidCost(): ApiError {
  return new ApiError(422, { code: "cost_invalid", message: "Hai chi phí phải là số lớn hơn 0." });
}
