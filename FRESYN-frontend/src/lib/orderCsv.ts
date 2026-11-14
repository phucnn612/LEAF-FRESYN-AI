import type { StoreRecommendations } from "../api";

const COLUMNS = ["product_code", "product_name", "recommended_qty", "unit", "target_date", "c_d", "c_t", "method"];

/**
 * Ô văn bản trong CSV. Tên hàng do người dùng đặt, nên ô bắt đầu bằng = + - @ (kể cả sau khoảng trắng) hoặc
 * bằng tab/xuống dòng được thêm dấu ' phía trước để Excel không chạy nó như công thức.
 */
function textCell(value: string | null): string {
  if (value === null || value === "") return "";
  const safe = /^(\s*[=+\-@]|[\t\r\n])/.test(value) ? `'${value}` : value;
  return /[",\r\n]/.test(safe) ? `"${safe.replace(/"/g, '""')}"` : safe;
}

/**
 * Số với dấu chấm thập phân (Excel và công cụ khác đọc không phụ thuộc ngôn ngữ), tối đa 6 chữ số thập phân như
 * giao diện và CSV nhập vào. Chỉ cắt sai số dấu phẩy động của phép nội suy: 8.484193999999999 -> 8.484194.
 */
function numberCell(value: number | null): string {
  return value === null ? "" : String(Number(value.toFixed(6)));
}

/**
 * Đơn nhập dạng CSV từ đúng dữ liệu API, không tính lại số nào. Chỉ các mặt hàng đã có mức nên có
 * (chưa có chi phí hoặc chưa đủ dữ liệu thì không có số để gửi đi). Có BOM UTF-8 để Excel đọc đúng tiếng Việt.
 */
export function buildOrderCsv(data: StoreRecommendations): string {
  const lines = [COLUMNS.join(",")];
  for (const item of data.items) {
    if (item.recommended_qty === null) continue;
    lines.push(
      [
        textCell(item.product_code),
        textCell(item.name),
        numberCell(item.recommended_qty),
        textCell(item.unit),
        data.target_date,
        numberCell(item.costs?.c_d ?? null),
        numberCell(item.costs?.c_t ?? null),
        textCell(item.method),
      ].join(","),
    );
  }
  return `﻿${lines.join("\r\n")}\r\n`;
}

export function orderCsvFileName(targetDate: string): string {
  return `don-nhap-${targetDate}.csv`;
}
