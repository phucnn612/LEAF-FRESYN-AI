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

/** Tải một tệp văn bản về máy ngay từ trình duyệt, không qua Backend. */
export function downloadTextFile(fileName: string, text: string, type = "text/csv;charset=utf-8"): void {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const link = document.createElement("a");
  link.href = url;
  link.download = fileName;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 0);
}
