import type { ApiErrorBody } from "./types";

/** Lỗi API theo khuôn `{error: {code, message, details}}` của Backend, hoặc lỗi mạng (status 0). */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details?: unknown;
  readonly totalErrors?: number | null;
  readonly totalConflicts?: number | null;

  constructor(status: number, body: ApiErrorBody) {
    super(body.message);
    this.name = "ApiError";
    this.status = status;
    this.code = body.code;
    this.details = body.details;
    this.totalErrors = body.total_errors;
    this.totalConflicts = body.total_conflicts;
  }
}
