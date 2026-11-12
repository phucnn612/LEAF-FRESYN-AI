// Định dạng để hiển thị. Không làm tròn số nghiệp vụ: giữ phần lẻ API trả về (tối đa 6 chữ số như CSV).
const quantityFormat = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 6 });
const moneyFormat = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 4 });
const ratioFormat = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 });
const percentFormat = new Intl.NumberFormat("vi-VN", { style: "percent", maximumFractionDigits: 1 });

export const EM_DASH = "—";

/** `normalized` là đơn vị của dữ liệu nghiên cứu, không phải đơn vị bán thật. */
export function isNormalizedUnit(unit: string): boolean {
  return unit === "normalized";
}

export function formatUnit(unit: string): string {
  return isNormalizedUnit(unit) ? "đơn vị chuẩn hóa" : unit;
}

/** `null` là chưa biết và hiển thị "—"; số 0 là số 0. */
export function formatNumber(value: number | null | undefined): string {
  return value == null ? EM_DASH : quantityFormat.format(value);
}

export function formatQuantity(value: number | null | undefined, unit: string): string {
  return value == null ? EM_DASH : `${quantityFormat.format(value)} ${formatUnit(unit)}`;
}

/** Chi phí theo đồng; với `normalized` chi phí theo đơn vị kịch bản nên không gắn "đ". */
export function formatCost(value: number, unit: string): string {
  return isNormalizedUnit(unit) ? moneyFormat.format(value) : `${moneyFormat.format(value)} đ`;
}

export function formatRatio(value: number): string {
  return ratioFormat.format(value);
}

/** 0.75 -> "75%". */
export function formatPercent(value: number | null | undefined): string {
  return value == null ? EM_DASH : percentFormat.format(value);
}

/** "2026-11-01" hoặc ISO datetime -> "01/11/2026". Tách chuỗi để không lệch ngày theo múi giờ. */
export function formatDate(iso: string | null | undefined): string {
  const match = iso ? /^(\d{4})-(\d{2})-(\d{2})/.exec(iso) : null;
  return match ? `${match[3]}/${match[2]}/${match[1]}` : EM_DASH;
}

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${ratioFormat.format(bytes / 1024)} KB`;
  return `${ratioFormat.format(bytes / (1024 * 1024))} MB`;
}

/**
 * Tỷ lệ trong câu giải thích: "khoảng 75%". Giá trị sát 0 hoặc sát 1 không được làm tròn thành
 * 0% hay 100%, vì như thế câu sẽ khẳng định điều mô hình không nói.
 */
export function formatShare(value: number): string {
  if (value > 0 && value < 0.001) return "dưới 0,1%";
  if (value < 1 && value > 0.999) return "hơn 99,9%";
  return `khoảng ${percentFormat.format(value)}`;
}
