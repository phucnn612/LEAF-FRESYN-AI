import { API_BASE_URL, USE_FIXTURES } from "../config";
import type { ApiErrorBody } from "./types";
import { ApiError } from "./errors";
import { mockRequest } from "./mock";

export { ApiError };

export interface RequestOptions {
  method?: "GET" | "POST" | "PUT";
  query?: Record<string, string | number | undefined>;
  /** Gửi JSON (Content-Type: application/json). */
  json?: unknown;
  /** Gửi multipart. Không tự đặt Content-Type để trình duyệt sinh boundary. */
  form?: FormData;
  signal?: AbortSignal;
}

export function buildUrl(path: string, query?: RequestOptions["query"]): string {
  const url = `${API_BASE_URL}${path}`;
  if (!query) return url;
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined) params.set(key, String(value));
  }
  const qs = params.toString();
  return qs ? `${url}?${qs}` : url;
}

export async function parseError(response: Response): Promise<ApiError> {
  try {
    const data = (await response.json()) as { error?: ApiErrorBody };
    if (data.error && typeof data.error.code === "string") {
      return new ApiError(response.status, data.error);
    }
  } catch {
    // Phản hồi không phải JSON theo khuôn lỗi: dùng thông điệp chung bên dưới.
  }
  return new ApiError(response.status, {
    code: "unexpected_response",
    message: "Máy chủ trả về phản hồi không đọc được.",
  });
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  if (USE_FIXTURES) return mockRequest<T>(path, options);

  const headers: Record<string, string> = {};
  let body: BodyInit | undefined;
  if (options.json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(options.json);
  } else if (options.form) {
    body = options.form;
  }

  let response: Response;
  try {
    response = await fetch(buildUrl(path, options.query), {
      method: options.method ?? "GET",
      headers,
      body,
      signal: options.signal,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError(0, {
      code: "network_error",
      message: "Không kết nối được tới máy chủ. Kiểm tra Backend đang chạy rồi thử lại.",
    });
  }

  if (!response.ok) throw await parseError(response);
  return (await response.json()) as T;
}
