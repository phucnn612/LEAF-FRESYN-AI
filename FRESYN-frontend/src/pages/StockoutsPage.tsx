import { useMemo, useState, type ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";
import { getDemand, getStockouts, type HourStockouts, type WeekdayStockouts } from "../api";
import DemandChart, { toDemandRows, type DemandRow } from "../components/charts/DemandChart";
import StockoutRateChart, { rateAxisTop, type RateRow } from "../components/charts/StockoutRateChart";
import Icon from "../components/Icon";
import Notice from "../components/Notice";
import { EmptyState, ErrorState, LoadingBlock } from "../components/StateBlocks";
import WarningList from "../components/WarningList";
import { formatDate, formatNumber, formatPercent, formatQuantity } from "../lib/format";
import { DAY_STATUS_LABEL, hourLabel, weekdayLabel, weekdayShort } from "../lib/labels";
import { sameScope, scopeKey, useScopeMismatch } from "../lib/scope";
import { useProductContext } from "./ProductLayout";

const RANGES = [
  { days: 30, label: "30 ngày" },
  { days: 90, label: "90 ngày" },
  { days: 0, label: "Tất cả" },
] as const;

export default function StockoutsPage() {
  const { product, scope } = useProductContext();
  const productId = product.product_id;

  const demand = useQuery({
    queryKey: scopeKey(scope, "demand", productId),
    queryFn: ({ signal }) => getDemand(productId, { signal }),
  });
  const stockouts = useQuery({
    queryKey: scopeKey(scope, "stockouts", productId),
    queryFn: ({ signal }) => getStockouts(productId, { signal }),
  });

  // Hai biểu đồ tỷ lệ đặt cạnh nhau dùng chung một trục, để cột cao bằng nhau nghĩa là tỷ lệ bằng nhau.
  const axisTop = rateAxisTop([...(stockouts.data?.by_hour ?? []), ...(stockouts.data?.by_weekday ?? [])].map((r) => r.stockout_rate));

  // Hai phản hồi phải cùng lượt với danh sách sản phẩm; lệch thì tải lại cả bộ, không ghép.
  const mismatch = useScopeMismatch(
    (!!demand.data && !sameScope(scope, demand.data)) || (!!stockouts.data && !sameScope(scope, stockouts.data)),
  );
  if (mismatch)
    return <Notice tone="info" title="Kết quả vừa được cập nhật" live>Đang tải lại theo lượt xử lý mới nhất…</Notice>;

  return (
    <div className="space-y-5">
      <Notice tone="info" title="Phần ước lượng thêm không phải số đo">
        Ngày hết hàng, sổ bán chỉ ghi được phần đã bán. Phần màu cam là nhu cầu hệ thống ước lượng thêm từ nhịp mua
        trong những giờ còn hàng, không kiểm đếm được bằng giao dịch.
      </Notice>
      <WarningList warnings={product.warnings} />

      {demand.isPending ? (
        <LoadingBlock label="Đang đọc lịch sử bán" lines={5} />
      ) : demand.isError ? (
        <ErrorState error={demand.error} onRetry={() => void demand.refetch()} />
      ) : demand.data.days.length === 0 ? (
        <EmptyState title="Chưa có lịch sử bán" description="Mặt hàng này chưa có ngày bán nào trong bộ dữ liệu đang dùng." />
      ) : (
        <DemandSection rows={toDemandRows(demand.data.days)} unit={demand.data.unit} />
      )}

      <div className="grid gap-5 lg:grid-cols-2">
        {stockouts.isPending ? (
          <>
            <LoadingBlock label="Đang đọc thống kê hết hàng theo giờ" />
            <LoadingBlock label="Đang đọc thống kê hết hàng theo thứ" />
          </>
        ) : stockouts.isError ? (
          <div className="lg:col-span-2">
            <ErrorState error={stockouts.error} onRetry={() => void stockouts.refetch()} />
          </div>
        ) : (
          <>
            <RateSection
              axisTop={axisTop}
              id="by-hour"
              title="Giờ nào hay hết hàng"
              hint={`Theo giờ trong ngày, múi giờ ${stockouts.data.timezone}.`}
              rows={stockouts.data.by_hour.map(hourRow)}
              firstColumn="Giờ"
            />
            <RateSection
              axisTop={axisTop}
              id="by-weekday"
              title="Thứ nào hay hết hàng"
              hint="Theo thứ trong tuần."
              rows={stockouts.data.by_weekday.map(weekdayRow)}
              firstColumn="Thứ"
            />
          </>
        )}
      </div>
    </div>
  );
}

function hourRow(item: HourStockouts): RateRow {
  return {
    key: item.hour,
    tick: String(item.hour).padStart(2, "0"),
    title: `${hourLabel(item.hour)}–${hourLabel((item.hour + 1) % 24)}`,
    rate: item.stockout_rate,
    known: item.known_count,
    stockout: item.stockout_count,
    unknown: item.unknown_count,
  };
}

function weekdayRow(item: WeekdayStockouts): RateRow {
  return {
    key: item.weekday,
    tick: weekdayShort(item.weekday),
    title: weekdayLabel(item.weekday),
    rate: item.stockout_rate,
    known: item.known_count,
    stockout: item.stockout_count,
    unknown: item.unknown_count,
  };
}

function DemandSection({ rows, unit }: { rows: DemandRow[]; unit: string }) {
  const [rangeDays, setRangeDays] = useState<number>(30);
  const visible = useMemo(() => (rangeDays > 0 ? rows.slice(-rangeDays) : rows), [rows, rangeDays]);
  const counts = useMemo(() => {
    const result = { stockout: 0, in_stock: 0, unknown: 0 };
    for (const row of visible) result[row.status] += 1;
    return result;
  }, [visible]);
  const first = visible[0];
  const last = visible[visible.length - 1];

  return (
    <div className="space-y-3">
      {/* Một hàng bộ lọc phía trên phần nó điều khiển (ô đếm, biểu đồ và bảng ngày); không nằm trong thẻ biểu đồ. */}
      {rows.length > RANGES[0].days && (
        <div className="flex flex-wrap items-center gap-3">
          <span id="range-label" className="t-subhead text-label-secondary">Khoảng ngày</span>
          <div
            role="group"
            aria-labelledby="range-label"
            className="inline-flex gap-1 rounded-md border border-separator bg-fill/70 p-0.5"
          >
            {RANGES.filter((r) => r.days === 0 || r.days < rows.length).map((range) => (
              <button
                key={range.days}
                type="button"
                aria-pressed={rangeDays === range.days}
                onClick={() => setRangeDays(range.days)}
                className={`t-subhead inline-flex min-h-[var(--hit)] items-center rounded px-3 transition-colors ${
                  rangeDays === range.days ? "bg-surface font-semibold text-label-accent shadow-xs border border-separator" : "text-label-secondary hover:text-label-accent"
                }`}
              >
                {range.label}
              </button>
            ))}
          </div>
        </div>
      )}
    <section aria-labelledby="demand-title" className="card space-y-5">
      <div>
        <h2 id="demand-title" className="t-headline">Lượng bán và nhu cầu theo ngày</h2>
        <p className="t-footnote tabular mt-1 text-label-secondary">
          {formatDate(first.date)} đến {formatDate(last.date)} · {formatNumber(visible.length)} ngày
        </p>
      </div>

      <dl className="grid grid-cols-3 gap-3">
        <Stat label="Ngày có hết hàng" value={counts.stockout} />
        <Stat label="Ngày còn hàng" value={counts.in_stock} />
        <Stat label="Ngày chưa biết" value={counts.unknown} />
      </dl>

      <DemandChart rows={visible} unit={unit} />

      <TableView summary="Xem số theo ngày">
        <table className="t-subhead w-full border-collapse text-left">
          <caption className="sr-only">Lượng bán và nhu cầu ước lượng theo ngày</caption>
          <thead className="t-footnote sticky top-0 bg-surface-elevated text-label-secondary">
            <tr>
              <th scope="col" className="py-2 pr-3 font-normal">Ngày</th>
              <th scope="col" className="py-2 pr-3 text-right font-normal">Bán được</th>
              <th scope="col" className="py-2 pr-3 text-right font-normal">Nhu cầu ước lượng</th>
              <th scope="col" className="py-2 font-normal">Tình trạng</th>
            </tr>
          </thead>
          <tbody>
            {[...visible].reverse().map((row) => (
              <tr key={row.date} className="border-t-[0.5px] border-separator">
                <td className="tabular py-2 pr-3">{formatDate(row.date)}</td>
                <td className="tabular py-2 pr-3 text-right">{formatQuantity(row.observed, unit)}</td>
                <td className="tabular py-2 pr-3 text-right">{formatQuantity(row.recovered, unit)}</td>
                <td className="py-2">
                  {DAY_STATUS_LABEL[row.status]}
                  {row.status === "stockout" && row.stockoutHours != null && (
                    <span className="tabular text-label-secondary"> · {formatNumber(row.stockoutHours)} giờ</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </TableView>
    </section>
    </div>
  );
}

function RateSection({
  id,
  title,
  hint,
  rows,
  firstColumn,
  axisTop,
}: {
  axisTop: number;
  id: string;
  title: string;
  hint: string;
  rows: RateRow[];
  firstColumn: string;
}) {
  const known = rows.some((row) => row.rate != null);
  return (
    <section aria-labelledby={`${id}-title`} className="card space-y-4">
      <div>
        <h2 id={`${id}-title`} className="t-headline">{title}</h2>
        <p className="t-footnote mt-1 text-label-secondary">
          {hint} Cột là tỷ lệ lần ghi nhận hết hàng; vòng xám là chưa có thông tin.
        </p>
      </div>
      {rows.length === 0 || !known ? (
        <p className="t-subhead text-label-secondary">
          Tệp chưa có thông tin hết hàng theo giờ cho mặt hàng này, nên chưa thống kê được.
        </p>
      ) : (
        <StockoutRateChart rows={rows} label={title} axisTop={axisTop} />
      )}
      {rows.length > 0 && (
        <TableView summary="Xem số chi tiết">
          <table className="t-subhead w-full border-collapse text-left">
            <caption className="sr-only">{title}</caption>
            <thead className="t-footnote sticky top-0 bg-surface-elevated text-label-secondary">
              <tr>
                <th scope="col" className="py-2 pr-3 font-normal">{firstColumn}</th>
                <th scope="col" className="py-2 pr-3 text-right font-normal">Tỷ lệ hết</th>
                <th scope="col" className="py-2 pr-3 text-right font-normal">Hết / có thông tin</th>
                <th scope="col" className="py-2 text-right font-normal">Chưa biết</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.key} className="border-t-[0.5px] border-separator">
                  <td className="tabular py-2 pr-3">{row.title}</td>
                  <td className="tabular py-2 pr-3 text-right">{row.rate == null ? "Chưa biết" : formatPercent(row.rate)}</td>
                  <td className="tabular py-2 pr-3 text-right">
                    {formatNumber(row.stockout)} / {formatNumber(row.known)}
                  </td>
                  <td className="tabular py-2 text-right">{formatNumber(row.unknown)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </TableView>
      )}
    </section>
  );
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-[var(--radius-md)] bg-[var(--fill-quaternary)] px-3 py-2.5">
      <dt className="t-footnote text-label-secondary">{label}</dt>
      <dd className="t-title-2 t-strong mt-0.5">{formatNumber(value)}</dd>
    </div>
  );
}

function TableView({ summary, children }: { summary: string; children: ReactNode }) {
  return (
    <details className="group t-subhead">
      <summary className="flex min-h-[var(--hit)] cursor-pointer items-center gap-2 text-tint">
        <Icon name="chevron" size={14} className="transition-transform group-open:rotate-90" />{summary}</summary>
      <div className="max-h-80 overflow-auto" tabIndex={0} role="region" aria-label={summary}>
        {children}
      </div>
    </details>
  );
}
