import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { DemandDay } from "../../api";
import { formatDate, formatNumber, formatQuantity } from "../../lib/format";
import { DAY_STATUS_LABEL, dayStockStatus, type DayStockStatus } from "../../lib/labels";
import {
  AXIS_TICK,
  BAR_MAX,
  GRID_STROKE,
  HOVER_CURSOR,
  Legend,
  LegendSwatch,
  TooltipCard,
  TooltipRow,
  topRoundedPath,
  type BarShapeProps,
} from "./chartParts";

export interface DemandRow {
  date: string;
  tick: string;
  observed: number;
  /** Phần nhu cầu ước lượng thêm = recovered_qty − observed_qty (chỉ để chồng cột; số gốc lấy từ API). */
  extra: number;
  recovered: number | null;
  stockoutHours: number | null;
  status: DayStockStatus;
}

export function toDemandRows(days: DemandDay[]): DemandRow[] {
  return days.map((day) => ({
    date: day.date,
    tick: formatDate(day.date).slice(0, 5),
    observed: day.observed_qty,
    extra: day.recovered_qty == null ? 0 : Math.max(day.recovered_qty - day.observed_qty, 0),
    recovered: day.recovered_qty,
    stockoutHours: day.stockout_hours,
    status: dayStockStatus(day.is_censored),
  }));
}

// Cột bán quan sát: bo đầu khi không có phần ước lượng chồng lên; ngày chưa biết có vòng xám phía trên.
function ObservedShape(props: BarShapeProps<DemandRow>) {
  const { x = 0, y = 0, width = 0, height = 0, payload } = props;
  const topped = (payload?.extra ?? 0) > 0;
  return (
    <g>
      <path
        d={topped ? `M${x},${y}h${width}v${height}h${-width}Z` : topRoundedPath(x, y, width, height)}
        fill="var(--viz-observed)"
      />
      {payload?.status === "unknown" && (
        <circle cx={x + width / 2} cy={y - 7} r={3.5} fill="none" stroke="var(--viz-unknown)" strokeWidth={1.5} />
      )}
    </g>
  );
}

// Phần ước lượng thêm: tách khỏi cột bên dưới bằng khe 2px màu nền, đầu bo 4px.
function ExtraShape(props: BarShapeProps<DemandRow>) {
  const { x = 0, y = 0, width = 0, height = 0 } = props;
  const gap = 2;
  if (height <= gap) return <g />;
  return <path d={topRoundedPath(x, y, width, height - gap)} fill="var(--viz-estimated)" />;
}

function DemandTooltip({ active, payload, unit }: { active?: boolean; payload?: { payload: DemandRow }[]; unit: string }) {
  const row = active ? payload?.[0]?.payload : undefined;
  if (!row) return null;
  return (
    <TooltipCard title={formatDate(row.date)}>
      <TooltipRow color="var(--viz-observed)" label="bán được (số đo)" value={formatQuantity(row.observed, unit)} />
      {row.recovered == null ? (
        <TooltipRow label="nhu cầu: chưa ước lượng được" value="—" />
      ) : (
        <>
          <TooltipRow color="var(--viz-estimated)" label="ước lượng thêm" value={formatQuantity(row.extra, unit)} />
          <TooltipRow label="nhu cầu ước lượng" value={formatQuantity(row.recovered, unit)} />
        </>
      )}
      <p className="text-label-secondary">
        {DAY_STATUS_LABEL[row.status]}
        {row.status === "stockout" && row.stockoutHours != null && ` (${formatNumber(row.stockoutHours)} giờ)`}
      </p>
    </TooltipCard>
  );
}

export default function DemandChart({ rows, unit }: { rows: DemandRow[]; unit: string }) {
  const hasUnknown = rows.some((r) => r.status === "unknown");
  const hasExtra = rows.some((r) => r.extra > 0);
  return (
    <figure className="space-y-3">
      <Legend
        items={[
          { key: "observed", label: "Bán được (số đo)", swatch: <LegendSwatch kind="bar" color="var(--viz-observed)" /> },
          ...(hasExtra
            ? [{ key: "extra", label: "Nhu cầu ước lượng thêm", swatch: <LegendSwatch kind="bar" color="var(--viz-estimated)" /> }]
            : []),
          ...(hasUnknown
            ? [{ key: "unknown", label: "Chưa biết có hết hàng", swatch: <LegendSwatch kind="ring" color="var(--viz-unknown)" /> }]
            : []),
        ]}
      />
      <div className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={rows} margin={{ top: 12, right: 4, bottom: 0, left: 0 }} barCategoryGap="20%">
            <CartesianGrid vertical={false} stroke={GRID_STROKE} />
            <XAxis dataKey="tick" tick={AXIS_TICK} tickLine={false} axisLine={{ stroke: GRID_STROKE }} minTickGap={16} />
            <YAxis
              tick={AXIS_TICK}
              tickLine={false}
              axisLine={false}
              width={44}
              allowDecimals={false}
              tickFormatter={(v: number) => formatNumber(v)}
            />
            <Tooltip cursor={HOVER_CURSOR} content={<DemandTooltip unit={unit} />} isAnimationActive={false} />
            <Bar dataKey="observed" stackId="d" maxBarSize={BAR_MAX} shape={ObservedShape} isAnimationActive={false} name="Bán được" />
            <Bar dataKey="extra" stackId="d" maxBarSize={BAR_MAX} shape={ExtraShape} isAnimationActive={false} name="Ước lượng thêm" />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <figcaption className="sr-only">
        Biểu đồ cột theo ngày: lượng bán quan sát và phần nhu cầu ước lượng thêm. Số chi tiết ở bảng bên dưới.
      </figcaption>
    </figure>
  );
}
