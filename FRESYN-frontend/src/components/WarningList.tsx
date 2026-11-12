import { warningLabel } from "../lib/labels";
import Notice from "./Notice";

/** Cảnh báo API gửi kèm theo mặt hàng. Không có cảnh báo thì không hiện gì. */
export default function WarningList({ warnings }: { warnings: string[] }) {
  if (warnings.length === 0) return null;
  return (
    <Notice tone="warning" title="Lưu ý về dữ liệu của mặt hàng này">
      <ul className={warnings.length > 1 ? "list-disc space-y-1 pl-5" : ""}>
        {warnings.map((code) => (
          <li key={code}>{warningLabel(code)}</li>
        ))}
      </ul>
    </Notice>
  );
}
