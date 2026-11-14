import type { ResultStatus } from "../api";
import { RESULT_STATUS_LABEL } from "../lib/labels";

// Nhãn thuộc tính theo phong cách thẻ tag Academic Tech (Soft Sage pastel tinh tế, kèm chấm trạng thái).
const BADGE_STYLES: Record<ResultStatus, { container: string; dot: string }> = {
  available: {
    container: "bg-fill text-success border-accent-line",
    dot: "bg-tint",
  },
  fallback: {
    container: "bg-warning-soft text-warning-strong border-warning-line",
    dot: "bg-orange",
  },
  unavailable: {
    container: "bg-fill-secondary text-label-secondary border-separator",
    dot: "bg-label-tertiary",
  },
};

export default function StatusBadge({ status }: { status: ResultStatus }) {
  const { container, dot } = BADGE_STYLES[status];
  return (
    <span className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border px-2.5 py-0.5 text-xs font-medium ${container}`}>
      <span aria-hidden="true" className={`size-1.5 rounded-full ${dot}`} />
      {RESULT_STATUS_LABEL[status]}
    </span>
  );
}
