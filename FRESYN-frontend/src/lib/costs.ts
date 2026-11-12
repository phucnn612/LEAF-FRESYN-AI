import type { CostInput } from "../api";

export type CostFieldResult = { ok: true; value: number } | { ok: false; error: string | null };

/**
 * Đọc chuỗi người dùng gõ thành chi phí. Chấp nhận dấu phẩy thập phân kiểu Việt ("1,5") và dấu chấm.
 * Ô trống trả `error: null`: chưa nhập thì chưa báo lỗi, nhưng cũng chưa hợp lệ.
 */
export function parseCost(raw: string): CostFieldResult {
  const text = raw.trim();
  if (text === "") return { ok: false, error: null };
  // "6.000" có thể là sáu nghìn hoặc sáu: không đoán, yêu cầu gõ lại cho rõ.
  if (/^\d{1,3}([.,]\d{3})+$/.test(text))
    return { ok: false, error: "Không dùng dấu ngăn hàng nghìn: nhập 6000 thay cho 6.000." };
  if (!/^\d+([.,]\d+)?$/.test(text)) return { ok: false, error: "Nhập một số, ví dụ 2000 hoặc 1,5." };
  const value = Number(text.replace(",", "."));
  if (!Number.isFinite(value)) return { ok: false, error: "Số quá lớn." };
  if (value <= 0) return { ok: false, error: "Chi phí phải lớn hơn 0." };
  return { ok: true, value };
}

/** Cặp chi phí hợp lệ để gọi API, hoặc `null` nếu một trong hai ô chưa hợp lệ. */
export function parseCostPair(rawDu: string, rawThieu: string): CostInput | null {
  const du = parseCost(rawDu);
  const thieu = parseCost(rawThieu);
  return du.ok && thieu.ok ? { c_d: du.value, c_t: thieu.value } : null;
}

export function sameCosts(a: CostInput | null | undefined, b: CostInput | null | undefined): boolean {
  return !!a && !!b && a.c_d === b.c_d && a.c_t === b.c_t;
}
