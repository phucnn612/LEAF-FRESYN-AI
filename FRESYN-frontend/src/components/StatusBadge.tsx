import type { ResultStatus } from "../api";
import { RESULT_STATUS_LABEL } from "../lib/labels";

// Chấm màu đi kèm nhãn chữ: trạng thái không bao giờ chỉ thể hiện bằng màu.
const DOT: Record<ResultStatus, string> = {
  available: "bg-[var(--green)]",
  fallback: "bg-[var(--orange)]",
  unavailable: "bg-[var(--label-tertiary)]",
};

export default function StatusBadge({ status }: { status: ResultStatus }) {
  return (
    <span className="t-footnote inline-flex items-center gap-1.5 whitespace-nowrap text-label-secondary">
      <span aria-hidden="true" className={`size-2 rounded-full ${DOT[status]}`} />
      {RESULT_STATUS_LABEL[status]}
    </span>
  );
}
