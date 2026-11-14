import type { ReactNode } from "react";
import Icon from "./Icon";

type Tone = "info" | "warning" | "error" | "success";

const TONE_STYLES: Record<Tone, { icon: "info" | "warning" | "error" | "success"; container: string; iconColor: string }> = {
  info: {
    icon: "info",
    container: "bg-fill border-accent-line text-label",
    iconColor: "text-tint",
  },
  warning: {
    icon: "warning",
    container: "bg-warning-soft border-warning-line text-warning-strong",
    iconColor: "text-orange",
  },
  error: {
    icon: "error",
    container: "bg-danger-soft border-danger-line text-danger-strong",
    iconColor: "text-red",
  },
  success: {
    icon: "success",
    container: "bg-fill border-accent-line text-success",
    iconColor: "text-tint",
  },
};

/** Khối ghi chú/thông báo theo phong cách Academic Tech Minimalism. */
export default function Notice({
  tone = "info",
  title,
  children,
  live = false,
}: {
  tone?: Tone;
  title?: string;
  children?: ReactNode;
  /** Đọc lên ngay với trình đọc màn hình (dùng cho lỗi và kết quả vừa xuất hiện). */
  live?: boolean;
}) {
  const { icon, container, iconColor } = TONE_STYLES[tone];
  return (
    <div
      className={`flex gap-3 rounded-[var(--radius-md)] border p-4 ${container}`}
      role={live ? (tone === "error" ? "alert" : "status") : undefined}
    >
      <Icon name={icon} size={20} className={`mt-0.5 shrink-0 ${iconColor}`} />
      <div className="min-w-0 flex-1">
        {title && <p className="t-headline">{title}</p>}
        {children && <div className={`t-subhead ${title ? "mt-1 opacity-90" : ""}`}>{children}</div>}
      </div>
    </div>
  );
}
