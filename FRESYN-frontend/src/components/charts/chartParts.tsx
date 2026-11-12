// Phần dùng chung của các biểu đồ cột (quy tắc dataviz: cột ≤ 24px, đầu cột bo 4px và vuông ở đáy,
// khe 2px màu nền giữa hai đoạn chồng, lưới mảnh, chữ không mang màu dữ liệu).
import type { ReactNode } from "react";

export const BAR_MAX = 24;
export const AXIS_TICK = { fill: "var(--label-secondary)", fontSize: 12 } as const;
export const GRID_STROKE = "var(--viz-grid)";
export const HOVER_CURSOR = { fill: "var(--fill-quaternary)" } as const;

/** Hình chữ nhật bo hai góc trên, đáy vuông (cột mọc từ một đường đáy). */
export function topRoundedPath(x: number, y: number, width: number, height: number, radius = 4): string {
  if (height <= 0 || width <= 0) return "";
  const r = Math.min(radius, width / 2, height);
  return [
    `M${x},${y + height}`,
    `V${y + r}`,
    `Q${x},${y} ${x + r},${y}`,
    `H${x + width - r}`,
    `Q${x + width},${y} ${x + width},${y + r}`,
    `V${y + height}`,
    "Z",
  ].join(" ");
}

/** Props Recharts truyền cho `shape` của một cột. */
export interface BarShapeProps<Row> {
  x?: number;
  y?: number;
  width?: number;
  height?: number;
  payload?: Row;
}

export function LegendSwatch({ kind, color }: { kind: "bar" | "ring"; color: string }) {
  return kind === "bar" ? (
    <span aria-hidden="true" className="inline-block size-3 rounded-[3px]" style={{ background: color }} />
  ) : (
    <span aria-hidden="true" className="inline-block size-2.5 rounded-full border-[1.5px]" style={{ borderColor: color }} />
  );
}

export function Legend({ items }: { items: { key: string; label: string; swatch: ReactNode }[] }) {
  return (
    <ul className="t-footnote flex flex-wrap gap-x-5 gap-y-1 text-label-secondary" aria-label="Chú thích">
      {items.map((item) => (
        <li key={item.key} className="inline-flex items-center gap-1.5">
          {item.swatch}
          {item.label}
        </li>
      ))}
    </ul>
  );
}

/** Khung chú thích nổi khi rê chuột hoặc dùng phím mũi tên: giá trị đậm, nhãn phụ. */
export function TooltipCard({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="glass t-footnote rounded-[var(--radius-sm)] px-3 py-2 text-label" style={{ borderRadius: "var(--radius-sm)" }}>
      <p className="t-strong tabular mb-1">{title}</p>
      <div className="space-y-0.5">{children}</div>
    </div>
  );
}

export function TooltipRow({ color, label, value }: { color?: string; label: string; value: string }) {
  return (
    <p className="tabular flex items-center gap-2">
      {color && <span aria-hidden="true" className="inline-block h-0.5 w-3 rounded-full" style={{ background: color }} />}
      <span className="t-strong">{value}</span>
      <span className="text-label-secondary">{label}</span>
    </p>
  );
}
