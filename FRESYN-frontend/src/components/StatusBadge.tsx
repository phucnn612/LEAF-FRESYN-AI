import type { ResultStatus } from "../api";
import { RESULT_STATUS_LABEL } from "../lib/labels";

// Nhãn thuộc tính theo phong cách thẻ tag Academic Tech (Soft Sage pastel tinh tế, kèm chấm trạng thái).
const BADGE_STYLES: Record<ResultStatus, { container: string; dot: string }> = {
  available: {
    container: "bg-[#E9F3EC] text-[#1E6C54] border-[#C3DEC9]",
    dot: "bg-[#237A60]",
  },
  fallback: {
    container: "bg-[#FCF5E8] text-[#8C5209] border-[#F5DCB5]",
    dot: "bg-[#D9730D]",
  },
  unavailable: {
    container: "bg-[#EFF2EE] text-[#526059] border-[#DCE2DB]",
    dot: "bg-[#7F8E87]",
  },
};

export default function StatusBadge({ status }: { status: ResultStatus }) {
  const { container, dot } = BADGE_STYLES[status];
  return (
    <span className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-xs font-medium border ${container}`}>
      <span aria-hidden="true" className={`size-1.5 rounded-full ${dot}`} />
      {RESULT_STATUS_LABEL[status]}
    </span>
  );
}
