export const API_BASE_URL: string = (
  import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000/api/v1"
).replace(/\/+$/, "");

export const USE_FIXTURES: boolean = import.meta.env.VITE_USE_FIXTURES === "true";

// Khớp MAX_FILE_BYTES trong FRESYN-backend/app/services/csv_reader.py. Backend không công bố
// giới hạn này qua API, nên chỉ dùng để phản hồi nhanh; Backend vẫn kiểm tra lại.
export const MAX_UPLOAD_BYTES = 20 * 1024 * 1024;
