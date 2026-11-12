import { MAX_UPLOAD_BYTES } from "../config";
import { formatFileSize } from "./format";

/** Kiểm tra nhanh trước khi gửi. Chỉ để phản hồi sớm; Backend kiểm tra lại toàn bộ. */
export function validateCsvFile(file: { name: string; size: number }): string | null {
  if (!/\.csv$/i.test(file.name)) return "Tệp phải có đuôi .csv.";
  if (file.size === 0) return "Tệp đang rỗng.";
  if (file.size > MAX_UPLOAD_BYTES)
    return `Tệp nặng ${formatFileSize(file.size)}, vượt giới hạn ${formatFileSize(MAX_UPLOAD_BYTES)}.`;
  return null;
}
