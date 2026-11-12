// Ba trạng thái bắt buộc của mọi khối dữ liệu: đang tải, rỗng, lỗi.
import type { ReactNode } from "react";
import { ApiError } from "../api";
import Icon, { type IconName } from "./Icon";

/** Khung giữ chỗ. `label` dành cho trình đọc màn hình. */
export function LoadingBlock({ label, lines = 3 }: { label: string; lines?: number }) {
  return (
    <div className="card" role="status" aria-busy="true">
      <span className="sr-only">{label}</span>
      <div aria-hidden="true" className="space-y-3">
        <div className="skeleton h-5 w-1/3" />
        {Array.from({ length: lines }, (_, i) => (
          <div key={i} className="skeleton h-4" style={{ width: `${90 - i * 14}%` }} />
        ))}
      </div>
    </div>
  );
}

/** Rỗng: nói rõ vì sao rỗng và bước tiếp theo, kèm tối đa một hành động. */
export function EmptyState({
  icon = "tray",
  title,
  description,
  action,
}: {
  icon?: IconName;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="card empty">
      <Icon name={icon} size={52} className="text-label-secondary" />
      <h2 className="t-title-2 t-strong">{title}</h2>
      <p>{description}</p>
      {action && <div className="mt-3">{action}</div>}
    </div>
  );
}

/** Lỗi: thông điệp từ API và nút thử lại. */
export function ErrorState({
  title = "Chưa tải được dữ liệu",
  error,
  onRetry,
}: {
  title?: string;
  error: unknown;
  onRetry?: () => void;
}) {
  return (
    <div className="card empty" role="alert">
      <Icon name="error" size={52} className="text-label-secondary" />
      <h2 className="t-title-2 t-strong">{title}</h2>
      <p>{errorMessage(error)}</p>
      {onRetry && (
        <button type="button" className="btn btn-gray mt-3" onClick={onRetry}>
          Thử lại
        </button>
      )}
    </div>
  );
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  return "Có lỗi không mong muốn. Thử lại sau.";
}

/**
 * Backend trả 404 `not_found` khi chưa có bộ dữ liệu, 409 `run_not_ready`/`run_failed` khi chưa có
 * kết quả thành công nào. Với người dùng đây là trạng thái rỗng, không phải sự cố.
 */
export function isNoDataError(error: unknown): error is ApiError {
  return error instanceof ApiError && ["not_found", "run_not_ready", "run_failed"].includes(error.code);
}
