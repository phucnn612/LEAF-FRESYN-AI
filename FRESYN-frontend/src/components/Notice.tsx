import type { ReactNode } from "react";
import Icon from "./Icon";

type Tone = "info" | "warning" | "error" | "success";

const TONE: Record<Tone, { icon: "info" | "warning" | "error" | "success"; color: string }> = {
  info: { icon: "info", color: "text-label-secondary" },
  warning: { icon: "warning", color: "text-warning" },
  error: { icon: "error", color: "text-danger" },
  success: { icon: "success", color: "text-success" },
};

/** Thông báo trong dòng nội dung. Màu chỉ ở biểu tượng; chữ giữ màu chữ chuẩn để luôn đọc được. */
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
  const { icon, color } = TONE[tone];
  return (
    <div
      className="flex gap-3 rounded-[var(--radius-md)] bg-[var(--fill-quaternary)] p-4"
      role={live ? (tone === "error" ? "alert" : "status") : undefined}
    >
      <Icon name={icon} size={22} className={`mt-px ${color}`} />
      <div className="min-w-0 flex-1">
        {title && <p className="t-headline">{title}</p>}
        {children && <div className={`t-subhead ${title ? "mt-1 text-label-secondary" : ""}`}>{children}</div>}
      </div>
    </div>
  );
}
