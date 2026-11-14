import { warningLabel } from "../lib/labels";
import Notice from "./Notice";

/** Cảnh báo API gửi kèm theo mặt hàng. Không có cảnh báo thì không hiện gì; nhiều cảnh báo thì gập lại một dòng. */
export default function WarningList({ warnings }: { warnings: string[] }) {
  if (warnings.length === 0) return null;
  return (
    <Notice tone="warning" title="Lưu ý về dữ liệu của mặt hàng này">
      {warnings.length === 1 ? (
        <p>{warningLabel(warnings[0])}</p>
      ) : (
        <details className="group">
          <summary className="flex min-h-[var(--hit)] cursor-pointer items-center">
            Có {warnings.length} lưu ý. Bấm để xem.
          </summary>
          <ul className="list-disc space-y-1 pl-5 pb-1">
            {warnings.map((code) => (
              <li key={code}>{warningLabel(code)}</li>
            ))}
          </ul>
        </details>
      )}
    </Notice>
  );
}
