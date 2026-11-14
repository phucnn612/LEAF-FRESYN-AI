// Nhãn tiếng Việt cho các mã do Backend/ML trả về. Mã lạ được hiển thị nguyên văn, không nuốt mất.
import type { ResultStatus } from "../api";

export const RESULT_STATUS_LABEL: Record<ResultStatus, string> = {
  available: "Có gợi ý",
  fallback: "Dự báo đơn giản",
  unavailable: "Chưa có gợi ý",
};

const WARNING_LABEL: Record<string, string> = {
  short_history: "Lịch sử bán còn ngắn nên hệ thống dùng cách tính đơn giản hơn.",
  missing_hourly_sales: "Tệp thiếu lượng bán theo giờ nên không ước lượng được nhu cầu bị che khuất.",
  missing_stockout_signal: "Tệp thiếu thông tin hết hàng theo giờ; những ngày đó được ghi là chưa biết.",
  shared_profile: "Mặt hàng chưa có ngày nào còn hàng cả ngày, nên dùng nhịp mua chung của cửa hàng.",
  unrecoverable_day: "Có ngày hết hàng gần như cả ngày; nhu cầu của những ngày đó không ước lượng được.",
  insufficient_forecast_data: "Chưa đủ dữ liệu để dự báo cho mặt hàng này.",
  alpha_clamped: "Tỷ lệ chi phí nằm ngoài dãy phân vị dự báo nên mức hàng lấy ở phân vị gần nhất.",
};

export function warningLabel(code: string): string {
  return WARNING_LABEL[code] ?? `Cảnh báo: ${code}`;
}

const METHOD_LABEL: Record<string, string> = {
  lightgbm_quantile: "Mô hình dự báo phân vị (LightGBM)",
  moving_average_7: "Trung bình 7 ngày gần nhất",
  fallback_baseline: "Dự báo đơn giản từ nhu cầu các ngày gần đây (dùng khi ít dữ liệu)",
};

export function methodLabel(method: string | null): string | null {
  return method ? (METHOD_LABEL[method] ?? method) : null;
}

const STEP_LABEL: Record<string, string> = {
  recovery: "Ước lượng nhu cầu những ngày hết hàng",
  features: "Chuẩn bị dữ liệu",
  backtest: "Kiểm tra trên lịch sử",
  forecast: "Dự báo cho ngày tiếp theo",
  validate: "Kiểm tra kết quả",
};

export function stepLabel(step: string | null): string {
  return step ? (STEP_LABEL[step] ?? step) : "Đang chờ tới lượt";
}

const RUN_ERROR_LABEL: Record<string, string> = {
  process_interrupted: "Lượt xử lý bị gián đoạn vì máy chủ khởi động lại.",
};

export function runErrorLabel(code: string | null): string {
  return code ? (RUN_ERROR_LABEL[code] ?? `Lượt xử lý gặp lỗi (${code}).`) : "Lượt xử lý gặp lỗi.";
}

// Mã lỗi theo dòng/cột của 422 csv_invalid, kèm hướng dẫn sửa.
const CSV_ERROR_HELP: Record<string, string> = {
  missing_column: "Thiếu cột bắt buộc. Thêm cột này vào dòng tiêu đề, đúng chữ hoa/thường.",
  missing_hour_column: "Cột theo giờ phải đủ cả 24 cột (00 đến 23) hoặc bỏ hẳn nhóm cột đó.",
  empty_table: "Tệp chỉ có dòng tiêu đề. Thêm ít nhất một dòng dữ liệu.",
  duplicate_product_date: "Một mã hàng có hai dòng cho cùng một ngày. Gộp lại hoặc xóa dòng trùng.",
  invalid_date: "Ngày phải theo dạng YYYY-MM-DD, ví dụ 2024-06-01.",
  date_out_of_range: "Tệp chỉ nhận 730 ngày gần nhất, tính từ ngày mới nhất trong tệp. Xóa các dòng cũ hơn.",
  invalid_quantity: "Số lượng chỉ gồm chữ số và dấu chấm thập phân, ví dụ 2.5. Không dùng dấu phẩy, số âm hay 1e3.",
  quantity_out_of_range: "Số lượng quá lớn hoặc có quá nhiều chữ số thập phân.",
  required: "Ô này đang trống. Điền giá trị cho mọi dòng (mã hàng và đơn vị bán là bắt buộc).",
  product_code_too_long: "Mã hàng quá dài (tối đa 1.024 byte). Rút gọn mã hàng.",
  unsupported_column: "Cột này không nằm trong tệp mẫu. Xóa cột hoặc đổi tên cho đúng.",
  hourly_sum_mismatch: "Tổng 24 cột lượng bán theo giờ khác lượng bán cả ngày (sale_qty). Kiểm tra lại số liệu.",
  inconsistent_unit: "Một mã hàng phải dùng cùng một đơn vị trên mọi dòng.",
  invalid_stockout: "Ô hết hàng chỉ nhận 1 (hết), 0 (còn) hoặc để trống (chưa biết).",
};

export function csvErrorHelp(code: string): string {
  return CSV_ERROR_HELP[code] ?? code;
}

// details.reason của 400/413 file_rejected.
const FILE_REJECT_LABEL: Record<string, string> = {
  csv_extension_required: "Tệp phải có đuôi .csv.",
  file_too_large: "Tệp vượt quá giới hạn kích thước.",
  invalid_encoding: "Tệp không phải UTF-8. Lưu lại tệp với mã hóa UTF-8.",
  invalid_csv: "Không đọc được tệp CSV. Xuất lại theo tệp mẫu, dùng dấu phẩy ngăn cột.",
  duplicate_header: "Dòng tiêu đề có cột bị lặp.",
  inconsistent_column_count: "Có dòng có số cột khác dòng tiêu đề. Kiểm tra dấu phẩy thừa hoặc thiếu.",
  too_many_columns: "Tệp có quá nhiều cột.",
  too_many_rows: "Tệp có quá nhiều dòng.",
  single_file_required: "Chỉ gửi một tệp mỗi lần.",
};

export function fileRejectLabel(reason: unknown): string {
  return typeof reason === "string"
    ? (FILE_REJECT_LABEL[reason] ?? `Tệp bị từ chối (${reason}).`)
    : "Tệp bị từ chối.";
}

/** weekday của API: 0 là thứ Hai (isodow − 1). */
const WEEKDAY_LABEL = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật"];
const WEEKDAY_SHORT = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"];

export function weekdayLabel(day: number): string {
  return WEEKDAY_LABEL[day] ?? `Ngày ${day}`;
}

export function weekdayShort(day: number): string {
  return WEEKDAY_SHORT[day] ?? String(day);
}

export function hourLabel(hour: number): string {
  return `${String(hour).padStart(2, "0")}:00`;
}

export type DayStockStatus = "stockout" | "in_stock" | "unknown";

/** is_censored: true có hết hàng, false đủ cờ xác nhận còn hàng, null thiếu tín hiệu để kết luận. */
export function dayStockStatus(isCensored: boolean | null): DayStockStatus {
  return isCensored === true ? "stockout" : isCensored === false ? "in_stock" : "unknown";
}

export const DAY_STATUS_LABEL: Record<DayStockStatus, string> = {
  stockout: "Có hết hàng",
  in_stock: "Còn hàng",
  unknown: "Chưa biết",
};
