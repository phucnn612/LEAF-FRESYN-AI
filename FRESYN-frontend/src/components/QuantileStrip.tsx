import type { Quantile } from "../api";
import { formatPercent, formatQuantity } from "../lib/format";
import Icon from "./Icon";

/**
 * Dãy phân vị dự báo trên một trục số lượng. Dạng "nhấn một điểm": các phân vị là chấm xám,
 * mức nên có là chấm màu nhấn. Chỉ ghi nhãn hai đầu và mức nên có; đủ số nằm ở bảng bên dưới.
 * Vị trí lấy thẳng từ giá trị API trả về, không tính lại số nghiệp vụ.
 */
export default function QuantileStrip({
  quantiles,
  recommendedQty,
  unit,
}: {
  quantiles: Quantile[];
  recommendedQty: number | null;
  unit: string;
}) {
  if (quantiles.length === 0) return null;
  const sorted = [...quantiles].sort((a, b) => a.level - b.level);
  const values = sorted.map((q) => q.value).concat(recommendedQty ?? []);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const position = (value: number) => (max === min ? 50 : ((value - min) / (max - min)) * 100);
  const first = sorted[0];
  const last = sorted[sorted.length - 1];

  return (
    <div>
      <div
        role="img"
        aria-label={`Dãy phân vị dự báo từ ${formatQuantity(first.value, unit)} đến ${formatQuantity(last.value, unit)}${
          recommendedQty != null ? `, mức nên có ${formatQuantity(recommendedQty, unit)}` : ""
        }. Số chi tiết ở bảng bên dưới.`}
        className="relative mx-3 h-24"
      >
        {/* Trục */}
        <div className="absolute inset-x-0 top-12 h-0.5 -translate-y-1/2 rounded-full bg-[var(--fill)]" />

        {sorted.map((q) => (
          <div
            key={q.level}
            className="group absolute top-12 flex size-6 -translate-x-1/2 -translate-y-1/2 items-center justify-center"
            style={{ left: `${position(q.value)}%` }}
          >
            <span className="size-2.5 rounded-full bg-[var(--label-secondary)] ring-2 ring-surface-elevated" />
            <Tooltip>
              {formatPercent(q.level)}: {formatQuantity(q.value, unit)}
            </Tooltip>
          </div>
        ))}

        {recommendedQty != null && (
          <div
            className="group absolute top-12 flex size-6 -translate-x-1/2 -translate-y-1/2 items-center justify-center"
            style={{ left: `${position(recommendedQty)}%` }}
          >
            <span className="size-3.5 rounded-full bg-tint-fill ring-2 ring-surface-elevated" />
            {/* Gần mép thì căn nhãn theo mép đó để không tràn khỏi thẻ. */}
            <span
              className={`t-footnote t-strong tabular absolute bottom-full mb-1 whitespace-nowrap ${
                position(recommendedQty) > 75 ? "right-0" : position(recommendedQty) < 25 ? "left-0" : ""
              }`}
            >
              Nên có {formatQuantity(recommendedQty, unit)}
            </span>
          </div>
        )}

        {/* Nhãn hai đầu, căn theo mép để không đè nhau */}
        <span className="t-footnote tabular absolute top-16 left-0 -ml-3 text-label-secondary">
          {formatPercent(first.level)} · {formatQuantity(first.value, unit)}
        </span>
        {last !== first && (
          <span className="t-footnote tabular absolute top-16 right-0 -mr-3 text-right text-label-secondary">
            {formatPercent(last.level)} · {formatQuantity(last.value, unit)}
          </span>
        )}
      </div>

      <details className="group mt-2">
        <summary className="flex min-h-[var(--hit)] cursor-pointer items-center gap-2 t-subhead text-tint">
          <Icon name="chevron" size={14} className="transition-transform group-open:rotate-90" />Xem số theo từng mức
        </summary>
      <table className="t-subhead w-full border-collapse text-left">
        <caption className="sr-only">Dãy phân vị dự báo</caption>
        <thead className="t-footnote text-label-secondary">
          <tr>
            <th scope="col" className="py-2 pr-4 font-normal">Khả năng nhu cầu không vượt quá</th>
            <th scope="col" className="py-2 text-right font-normal">Mức hàng</th>
          </tr>
        </thead>
        <tbody>
          {sorted.map((q) => (
            <tr key={q.level} className="border-t-[0.5px] border-separator">
              <td className="tabular py-2 pr-4">{formatPercent(q.level)}</td>
              <td className="tabular py-2 text-right">{formatQuantity(q.value, unit)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      </details>
    </div>
  );
}

function Tooltip({ children }: { children: React.ReactNode }) {
  return (
    <span className="t-footnote tabular pointer-events-none absolute top-full z-10 mt-1 hidden whitespace-nowrap rounded-[var(--radius-xs)] bg-[var(--label)] px-2 py-1 text-[var(--bg)] group-hover:block">
      {children}
    </span>
  );
}
