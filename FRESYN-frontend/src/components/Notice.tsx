import type { ReactNode } from "react";
import Icon from "./Icon";

type Tone = "info" | "warning" | "error" | "success";

const TONE_STYLES: Record<Tone, { icon: "info" | "warning" | "error" | "success"; container: string; iconColor: string }> = {
  info: {
    icon: "info",
    container: "bg-[#E9F3EC] border-[#D2E4D7] text-label",
    iconColor: "text-[#237A60]",
  },
  warning: {
    icon: "warning",
    container: "bg-[#FCF5E8] border-[#F5DCB5] text-[#8C5209]",
    iconColor: "text-[#D9730D]",
  },
  error: {
    icon: "error",
    container: "bg-[#FCEFEF] border-[#F6D0D0] text-[#9A2222]",
    iconColor: "text-[#C53B3B]",
  },
  success: {
    icon: "success",
    container: "bg-[#E9F3EC] border-[#C3DEC9] text-[#144837]",
    iconColor: "text-[#237A60]",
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
      className={`flex gap-3 rounded-md border p-3.5 ${container}`}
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
