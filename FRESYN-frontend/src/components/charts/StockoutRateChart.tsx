import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { formatNumber, formatPercent } from "../../lib/format";
import { AXIS_TICK, BAR_MAX, GRID_STROKE, HOVER_CURSOR, TooltipCard, TooltipRow, topRoundedPath, type BarShapeProps } from "./chartParts";

export interface RateRow {
  key: number;
  tick: string;
  title: string;
  /** stockout_rate từ API (0–1); null khi không có lần ghi nhận nào để kết luận. */
  rate: number | null;
  known: number;
  stockout: number;
  unknown: number;
}

// Một chuỗi số nên không cần hộp chú thích: tiêu đề nói rõ đang vẽ gì.
// Ô chưa biết (rate null) không có cột, chỉ có vòng xám ở đáy để không lẫn với 0%.
function RateShape(props: BarShapeProps<RateRow> & { background?: { y?: number | null; height?: number | null } }) {
  const { x = 0, y = 0, width = 0, height = 0, payload, background } = props;
  if (payload?.rate == null) {
    const base = (background?.y ?? 0) + (background?.height ?? 0);
    return <circle cx={x + width / 2} cy={base - 6} r={3.5} fill="none" stroke="var(--viz-unknown)" strokeWidth={1.5} />;
  }
  return <path d={topRoundedPath(x, y, width, height)} fill="var(--viz-observed)" />;
}

function RateTooltip({ active, payload }: { active?: boolean; payload?: { payload: RateRow }[] }) {
  const row = active ? payload?.[0]?.payload : undefined;
  if (!row) return null;
  return (
    <TooltipCard title={row.title}>
      {row.rate == null ? (
        <TooltipRow label="chưa có thông tin hết hàng" value="Chưa biết" />
      ) : (
        <TooltipRow color="var(--viz-observed)" label="số lần ghi nhận là hết hàng" value={formatPercent(row.rate)} />
      )}
      <p className="tabular text-label-secondary">
        {formatNumber(row.stockout)} hết trên {formatNumber(row.known)} lần có thông tin
        {row.unknown > 0 && `, ${formatNumber(row.unknown)} lần chưa biết`}
      </p>
    </TooltipCard>
  );
}

/** Mốc trên của trục: làm tròn lên bội của 25% (tối đa 100%), tối thiểu 25%. Đáy luôn là 0%. */
export function rateAxisTop(rates: (number | null)[]): number {
  const max = Math.max(0, ...rates.map((r) => r ?? 0));
  return Math.min(1, Math.max(0.25, Math.ceil(max / 0.25) * 0.25));
}

export default function StockoutRateChart({ rows, label, axisTop }: { rows: RateRow[]; label: string; axisTop: number }) {
  // Ô chưa biết vẫn cần một giá trị để có vùng rê chuột; 0 không được vẽ (shape xử lý riêng).
  const data = rows.map((row) => ({ ...row, plotted: row.rate ?? 0 }));
  const top = axisTop;
  const step = top <= 0.25 ? 0.05 : top <= 0.5 ? 0.1 : 0.25;
  const ticks = Array.from({ length: Math.round(top / step) + 1 }, (_, i) => Math.round(i * step * 100) / 100);
  return (
    <figure>
      <div className="h-48">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 8, right: 4, bottom: 0, left: 0 }} barCategoryGap="20%">
            <CartesianGrid vertical={false} stroke={GRID_STROKE} />
            <XAxis dataKey="tick" tick={AXIS_TICK} tickLine={false} axisLine={{ stroke: GRID_STROKE }} minTickGap={6} />
            <YAxis
              domain={[0, top]}
              ticks={ticks}
              tick={AXIS_TICK}
              tickLine={false}
              axisLine={false}
              width={44}
              tickFormatter={(v: number) => formatPercent(v)}
            />
            <Tooltip cursor={HOVER_CURSOR} content={<RateTooltip />} isAnimationActive={false} />
            <Bar dataKey="plotted" maxBarSize={BAR_MAX} shape={RateShape} isAnimationActive={false} name="Tỷ lệ hết hàng" />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <figcaption className="sr-only">{label}. Số chi tiết ở bảng bên dưới.</figcaption>
    </figure>
  );
}
