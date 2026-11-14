import { useId, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { getStoreRecommendations, type StoreRecommendationItem, type StoreRecommendations } from "../api";
import BulkCostsPanel from "../components/BulkCostsPanel";
import Icon from "../components/Icon";
import Notice from "../components/Notice";
import { EmptyState, ErrorState, LoadingBlock, isNoDataError } from "../components/StateBlocks";
import StatusBadge from "../components/StatusBadge";
import { downloadTextFile } from "../lib/file";
import { formatCost, formatDate, formatNumber, formatUnit, isNormalizedUnit } from "../lib/format";
import { buildOrderCsv, orderCsvFileName } from "../lib/orderCsv";
import { STORE_RECOMMENDATIONS_KEY, useActiveDataset, useScopeMismatch } from "../lib/scope";
import { normalize } from "../lib/text";

type Filter = "all" | "no-cost" | "unavailable";
type Kind = "ready" | "no-cost" | "unavailable";

const FILTERS: { key: Filter; label: string }[] = [
  { key: "all", label: "Tất cả" },
  { key: "no-cost", label: "Chưa có chi phí" },
  { key: "unavailable", label: "Chưa có gợi ý" },
];

/** Có số để nhập, thiếu chi phí để tính, hoặc chưa đủ dữ liệu để dự báo. */
function kindOf(item: StoreRecommendationItem): Kind {
  if (item.recommended_qty !== null) return "ready";
  return item.result_status === "unavailable" ? "unavailable" : "no-cost";
}

const nameOf = (item: StoreRecommendationItem) => item.name ?? item.product_code;
const detailPath = (item: StoreRecommendationItem) => `/san-pham/${item.product_id}/goi-y`;

export default function OrderPage() {
  const order = useQuery({
    queryKey: STORE_RECOMMENDATIONS_KEY,
    queryFn: ({ signal }) => getStoreRecommendations({ signal }),
  });
  const active = useActiveDataset();
  // Đơn nhập và bộ dữ liệu đang dùng phải cùng một lượt; lệch thì tải lại cả hai.
  const mismatch = useScopeMismatch(
    !!order.data && !!active.data &&
      (active.data.dataset_id !== order.data.dataset_id || active.data.active_run_id !== order.data.run_id),
  );

  return (
    <div className="max-w-[1240px] mx-auto space-y-6">
      <header>
        <h1 className="t-large-title t-strong text-label-accent">Đơn nhập</h1>
        <p className="t-prose mt-2 max-w-prose text-label-secondary">
          {order.data ? (
            <>Mức hàng nên có cho ngày <span className="tabular">{formatDate(order.data.target_date)}</span>, cho cả cửa hàng.</>
          ) : (
            "Mức hàng nên có của mọi mặt hàng cho ngày kế tiếp."
          )}
        </p>
        {/* Chỉ hiện khi in: tiêu đề của tờ đơn, và chỉ khi đơn nhập cùng lượt với bộ dữ liệu đang dùng. */}
        {order.data && active.data && !mismatch && (
          <p className="print-only t-footnote mt-1">
            Đơn nhập cho ngày {formatDate(order.data.target_date)} · dữ liệu: {active.data.file_name}
          </p>
        )}
      </header>

      {mismatch && (order.isError || active.isError) ? (
        // Tải lại để khớp lượt đã lỗi: đừng giữ mãi thông báo "đang tải lại", cho thử lại cả hai truy vấn.
        <ErrorState
          error={order.error ?? active.error}
          onRetry={() => {
            void order.refetch();
            void active.refetch();
          }}
        />
      ) : mismatch ? (
        <Notice tone="info" title="Kết quả vừa được cập nhật" live>Đang tải lại theo lượt xử lý mới nhất…</Notice>
      ) : order.isPending ? (
        <LoadingBlock label="Đang đọc đơn nhập" lines={5} />
      ) : order.isError ? (
        isNoDataError(order.error) ? (
          <NoData />
        ) : (
          <ErrorState error={order.error} onRetry={() => void order.refetch()} />
        )
      ) : order.data.items.length === 0 ? (
        <NoData />
      ) : (
        <OrderList data={order.data} />
      )}
    </div>
  );
}

function OrderList({ data }: { data: StoreRecommendations }) {
  const [filter, setFilter] = useState<Filter>("all");
  const [search, setSearch] = useState("");
  const searchId = useId();

  const counts = useMemo(() => {
    const result: Record<Kind, number> = { ready: 0, "no-cost": 0, unavailable: 0 };
    for (const item of data.items) result[kindOf(item)] += 1;
    return result;
  }, [data.items]);

  const visible = useMemo(() => {
    const needle = normalize(search.trim());
    return data.items.filter((item) => {
      if (filter !== "all" && kindOf(item) !== filter) return false;
      return !needle || normalize(`${item.name ?? ""} ${item.product_code}`).includes(needle);
    });
  }, [data.items, filter, search]);

  const hasNormalized = data.items.some((item) => isNormalizedUnit(item.unit));

  return (
    <>
      <dl className="no-print grid grid-cols-3 gap-3">
        <Stat label="Có mức nên có" value={counts.ready} />
        <Stat label="Chưa có chi phí" value={counts["no-cost"]} attention={counts["no-cost"] > 0} />
        <Stat label="Chưa đủ dữ liệu" value={counts.unavailable} />
      </dl>

      {counts["no-cost"] > 0 && (
        <div className="no-print">
          <Notice tone="warning" title={`${formatNumber(counts["no-cost"])} mặt hàng chưa có chi phí`}>
            Hệ thống chỉ tính mức nên có khi biết chi phí khi dư và khi thiếu của mặt hàng, nên chưa có số cho các
            mặt hàng này. Đặt chi phí chung ở khối bên dưới, hoặc mở từng mặt hàng.
          </Notice>
        </div>
      )}

      <BulkCostsPanel items={data.items} />

      <div className="no-print flex flex-wrap items-center gap-3">
        <div
          role="group"
          aria-label="Lọc đơn nhập"
          className="inline-flex gap-1 rounded-md border border-separator bg-fill/70 p-0.5"
        >
          {FILTERS.map(({ key, label }) => (
            <button
              key={key}
              type="button"
              aria-pressed={filter === key}
              onClick={() => setFilter(key)}
              className={`t-subhead inline-flex min-h-[var(--hit)] items-center rounded px-3 transition-colors ${
                filter === key
                  ? "bg-surface font-semibold text-label-accent shadow-xs border border-separator"
                  : "text-label-secondary hover:text-label-accent"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
        <label htmlFor={searchId} className="search min-w-[12rem] flex-1">
          <Icon name="search" size={18} />
          <span className="sr-only">Tìm theo tên hoặc mã</span>
          <input
            id={searchId}
            type="search"
            placeholder="Tìm theo tên hoặc mã"
            autoComplete="off"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </label>
        <div className="flex gap-2">
          <button type="button" className="btn btn-gray gap-2" onClick={() => window.print()}>
            <Icon name="print" size={18} />
            In đơn nhập
          </button>
          <button
            type="button"
            className="btn btn-filled gap-2"
            disabled={counts.ready === 0}
            onClick={() => downloadTextFile(orderCsvFileName(data.target_date), buildOrderCsv(data))}
          >
            <Icon name="download" size={18} />
            Tải CSV
          </button>
        </div>
      </div>
      {counts.ready < data.items.length && (
        <p className="no-print t-footnote -mt-3 text-label-secondary">
          Tệp CSV chỉ gồm {formatNumber(counts.ready)} mặt hàng đã có mức nên có.
        </p>
      )}

      {(filter !== "all" || search.trim()) && (
        <p className="print-only t-footnote">
          Bản in này chỉ gồm {formatNumber(visible.length)} trên {formatNumber(data.items.length)} mặt hàng theo bộ lọc đang chọn.
        </p>
      )}

      <section aria-labelledby="order-count">
        <h2 id="order-count" className="group-title tabular" aria-live="polite">
          {filter !== "all" || search.trim()
            ? `${formatNumber(visible.length)} trên ${formatNumber(data.items.length)} mặt hàng`
            : `${formatNumber(visible.length)} mặt hàng`}
        </h2>

        {visible.length === 0 ? (
          <div className="card">
            <p className="t-headline">Không có mặt hàng nào phù hợp</p>
            <p className="t-subhead mt-1 text-label-secondary">Đổi bộ lọc hoặc tìm bằng mã hàng hoặc một phần của tên.</p>
          </div>
        ) : (
          <>
            <div className="order-table-wrap card hidden overflow-x-auto p-0 sm:block">
              <table className="t-subhead w-full border-collapse text-left">
                <caption className="sr-only">Mức hàng nên có của từng mặt hàng</caption>
                <thead className="t-footnote text-label-secondary">
                  <tr>
                    <th scope="col" className="px-4 py-3 font-normal">Mặt hàng</th>
                    <th scope="col" className="px-4 py-3 text-right font-normal">Mức nên có</th>
                    <th scope="col" className="px-4 py-3 font-normal">Cách tính</th>
                    <th scope="col" className="px-4 py-3 font-normal">Chi phí</th>
                    <th scope="col" className="no-print px-4 py-3 font-normal"><span className="sr-only">Chi tiết</span></th>
                  </tr>
                </thead>
                <tbody>
                  {visible.map((item) => (
                    <tr key={item.product_id} className="border-t-[0.5px] border-separator">
                      <td className="px-4 py-3">
                        <span className="block break-words font-semibold text-label-accent">{nameOf(item)}</span>
                        {item.name && <span className="t-footnote font-mono text-label-secondary">{item.product_code}</span>}
                      </td>
                      <td className="px-4 py-3 text-right"><Quantity item={item} /></td>
                      <td className="px-4 py-3"><StatusBadge status={item.result_status} /></td>
                      <td className="tabular px-4 py-3 text-label-secondary"><Costs item={item} /></td>
                      <td className="no-print px-4 py-3 text-right">
                        <Link to={detailPath(item)} className="inline-flex min-h-[var(--hit)] items-center gap-1 font-semibold text-tint hover:underline">
                          Chi tiết<Icon name="chevron" size={14} />
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <ul className="order-cards list sm:hidden">
              {visible.map((item) => (
                <li key={item.product_id}>
                  <Link to={detailPath(item)} className="row items-start py-3.5">
                    <span className="min-w-0 flex-1 space-y-1.5">
                      <span className="block break-words font-semibold text-label-accent">{nameOf(item)}</span>
                      <span className="t-footnote tabular flex flex-wrap items-center gap-x-2 gap-y-1 text-label-secondary">
                        <StatusBadge status={item.result_status} />
                        <Costs item={item} />
                      </span>
                    </span>
                    <span className="shrink-0 text-right"><Quantity item={item} /></span>
                  </Link>
                </li>
              ))}
            </ul>
          </>
        )}
      </section>

      <Assumptions data={data} />
      {hasNormalized && (
        <p className="print-only t-footnote">
          Dữ liệu nghiên cứu: Dingdong-Inc, FreshRetailNet-50K (CC BY 4.0). Lượng bán đã chuẩn hóa, không mang đơn vị kg hay tiền.
        </p>
      )}
    </>
  );
}

function Quantity({ item }: { item: StoreRecommendationItem }) {
  if (item.recommended_qty !== null) {
    return (
      <span className="tabular">
        <span className="text-xl font-bold text-label-accent">{formatNumber(item.recommended_qty)}</span>{" "}
        <span className="text-sm text-label-secondary">{formatUnit(item.unit)}</span>
      </span>
    );
  }
  if (item.result_status === "unavailable") return <span className="text-label-secondary">Chưa đủ dữ liệu</span>;
  return <span className="font-medium text-warning">Chưa đặt chi phí</span>;
}

function Costs({ item }: { item: StoreRecommendationItem }) {
  if (!item.costs) return <span>Chưa đặt</span>;
  return (
    <span>
      dư {formatCost(item.costs.c_d, item.unit)} · thiếu {formatCost(item.costs.c_t, item.unit)}
    </span>
  );
}

/** Giả định do API trả về, hiển thị cạnh kết quả (cả khi in). */
function Assumptions({ data }: { data: StoreRecommendations }) {
  const { delivery, carryover_stock, pack_rounding } = data.assumptions;
  const notApplied = [
    carryover_stock === "not_applied" && "chưa trừ hàng tồn",
    pack_rounding === "not_applied" && "chưa làm tròn theo thùng hoặc bó",
  ].filter(Boolean);
  return (
    <p className="t-footnote max-w-prose text-label-secondary">
      {delivery === "before_opening" && "Giả định hàng về trước giờ mở cửa. "}
      {notApplied.length > 0 && `Các mức này ${notApplied.join(" và ")}.`}
    </p>
  );
}

function Stat({ label, value, attention = false }: { label: string; value: number; attention?: boolean }) {
  return (
    <div className="rounded-[var(--radius-md)] bg-[var(--fill-quaternary)] px-3 py-2.5">
      <dt className="t-footnote text-label-secondary">{label}</dt>
      <dd className={`t-title-2 t-strong tabular mt-0.5 ${attention ? "text-warning" : ""}`}>{formatNumber(value)}</dd>
    </div>
  );
}

function NoData() {
  return (
    <EmptyState
      title="Chưa có dữ liệu"
      description="Hãy tải tệp CSV ở trang Nhập dữ liệu. Đơn nhập hiện ra khi tệp được xử lý xong."
      action={<Link to="/tai-du-lieu" className="btn btn-filled">Tới trang Nhập dữ liệu</Link>}
    />
  );
}
