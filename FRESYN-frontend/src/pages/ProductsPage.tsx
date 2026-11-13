import { useId, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { getProducts, type ProductSummary, type ResultStatus } from "../api";
import { RESULTS_KEY, useActiveDataset, useScopeMismatch } from "../lib/scope";
import Icon from "../components/Icon";
import { EmptyState, ErrorState, LoadingBlock, isNoDataError } from "../components/StateBlocks";
import StatusBadge from "../components/StatusBadge";
import { formatDate, formatNumber, formatUnit } from "../lib/format";

type SortKey = "name" | "days" | "status";

const SORT_LABEL: Record<SortKey, string> = {
  name: "Tên hoặc mã",
  days: "Lịch sử dài nhất",
  status: "Trạng thái kết quả",
};

const STATUS_ORDER: Record<ResultStatus, number> = { available: 0, fallback: 1, unavailable: 2 };
const collator = new Intl.Collator("vi", { numeric: true, sensitivity: "base" });

export function displayName(product: ProductSummary): string {
  return product.name ?? product.product_code;
}

function sortProducts(products: ProductSummary[], key: SortKey): ProductSummary[] {
  const byName = (a: ProductSummary, b: ProductSummary) => collator.compare(displayName(a), displayName(b));
  return [...products].sort((a, b) => {
    if (key === "days") return b.observed_days - a.observed_days || byName(a, b);
    if (key === "status") return STATUS_ORDER[a.result_status] - STATUS_ORDER[b.result_status] || byName(a, b);
    return byName(a, b);
  });
}

/** Tìm không phân biệt hoa thường và dấu: "ca chua" khớp "Cà chua". */
function normalize(text: string): string {
  return text.normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/gi, "d").toLowerCase();
}

export default function ProductsPage() {
  const products = useQuery({ queryKey: [...RESULTS_KEY, "products"], queryFn: ({ signal }) => getProducts({ signal }) });
  const [search, setSearch] = useState("");
  const [sortKey, setSortKey] = useState<SortKey>("name");
  const searchId = useId();
  const sortId = useId();

  // Danh sách sản phẩm và bộ dữ liệu đang dùng phải cùng một lượt; lệch thì tải lại cả hai.
  const active = useActiveDataset();
  useScopeMismatch(
    !!products.data && !!active.data &&
      (active.data.dataset_id !== products.data.dataset_id || active.data.active_run_id !== products.data.run_id),
  );

  const all = products.data?.products;
  const visible = useMemo(() => {
    if (!all) return [];
    const needle = normalize(search.trim());
    const matched = needle
      ? all.filter((p) => normalize(`${p.name ?? ""} ${p.product_code}`).includes(needle))
      : all;
    return sortProducts(matched, sortKey);
  }, [all, search, sortKey]);

  return (
    <div className="max-w-[1240px] mx-auto space-y-6">
      <header>
        <h1 className="t-large-title t-strong text-label-accent">Sản phẩm</h1>
        <p className="t-prose mt-2 max-w-prose text-label-secondary">
          Chọn một mặt hàng để xem gợi ý nhập và phân tích hết hàng.
        </p>
      </header>

      {/* Dải tóm tắt bộ dữ liệu đang hoạt động — Giúp màn hình không bị trống rỗng khi ít sản phẩm */}
      {active.data && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-separator/80 bg-surface px-4 py-3 text-xs text-label-secondary shadow-2xs motion-card">
          <div className="flex items-center gap-2 min-w-0">
            <span className="flex size-2 rounded-full bg-tint shrink-0" />
            <span className="font-semibold text-label-accent truncate">
              {active.data.file_name}
            </span>
            <span className="text-separator hidden sm:inline">·</span>
            <span className="tabular hidden sm:inline">
              {formatNumber(active.data.summary.products)} mặt hàng · {formatNumber(active.data.summary.rows)} dòng quan sát
            </span>
          </div>
          <div className="flex items-center gap-3 shrink-0">
            <span className="tabular text-xs text-label-secondary">
              {formatDate(active.data.summary.date_min)} — {formatDate(active.data.summary.date_max)}
            </span>
            <Link to="/tai-du-lieu" className="inline-flex min-h-[var(--hit)] items-center text-xs font-semibold text-tint hover:underline">
              Đổi tệp CSV
            </Link>
          </div>
        </div>
      )}

      {products.isPending ? (
        <LoadingBlock label="Đang đọc danh sách sản phẩm" lines={4} />
      ) : products.isError ? (
        isNoDataError(products.error) ? (
          <NoData />
        ) : (
          <ErrorState error={products.error} onRetry={() => void products.refetch()} />
        )
      ) : products.data.products.length === 0 ? (
        <NoData />
      ) : (
        <>
          <div className="flex flex-wrap items-center gap-3">
            <label htmlFor={searchId} className="search min-w-[14rem] flex-1">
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
            <div className="flex items-center gap-2">
              <label htmlFor={sortId} className="t-subhead text-label-secondary">Sắp xếp</label>
              <select
                id={sortId}
                className="field w-auto pr-8 cursor-pointer"
                value={sortKey}
                onChange={(event) => setSortKey(event.target.value as SortKey)}
              >
                {(Object.keys(SORT_LABEL) as SortKey[]).map((key) => (
                  <option key={key} value={key}>{SORT_LABEL[key]}</option>
                ))}
              </select>
            </div>
          </div>

          <section aria-labelledby="products-count">
            <h2 id="products-count" className="group-title tabular" aria-live="polite">
              {search.trim()
                ? `${formatNumber(visible.length)} trên ${formatNumber(products.data.products.length)} mặt hàng`
                : `${formatNumber(visible.length)} mặt hàng`}
            </h2>
            {visible.length === 0 ? (
              <div className="card">
                <p className="t-headline">Không có mặt hàng nào khớp “{search.trim()}”</p>
                <p className="t-subhead mt-1 text-label-secondary">Thử tìm bằng mã hàng hoặc một phần của tên.</p>
              </div>
            ) : (
              <ul className="list shadow-2xs">
                {visible.map((product) => (
                  <li key={product.product_id}>
                    <ProductRow product={product} />
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </div>
  );
}

function ProductRow({ product }: { product: ProductSummary }) {
  return (
    <Link
      to={`/san-pham/${product.product_id}/goi-y`}
      className="row group hover:bg-fill-hover transition-all duration-200 py-3.5"
    >
      <span className="min-w-0 flex-1">
        <span className="text-base font-semibold block break-words text-label-accent group-hover:text-tint transition-colors">
          {displayName(product)}
        </span>
        <span className="t-footnote tabular flex flex-wrap items-center gap-1.5 text-label-secondary mt-1 text-sm">
          {product.name && <span className="font-mono text-label-secondary">{product.product_code} ·</span>}
          <span className="inline-flex items-center rounded bg-fill px-2 py-0.5 text-xs font-semibold text-tint">
            {formatUnit(product.unit)}
          </span>
          <span>
            {formatNumber(product.observed_days)} ngày ({formatDate(product.date_min)} đến {formatDate(product.date_max)})
          </span>
        </span>
      </span>
      <StatusBadge status={product.result_status} />
      {product.warnings.length > 0 && (
        <span className="inline-flex text-warning" title={`${product.warnings.length} lưu ý về dữ liệu`}>
          <Icon name="warning" size={18} />
          <span className="sr-only">Có {product.warnings.length} lưu ý về dữ liệu</span>
        </span>
      )}
      <Icon name="chevron" size={16} className="text-label-tertiary group-hover:text-tint group-hover:translate-x-1 transition-all duration-200" />
    </Link>
  );
}

function NoData() {
  return (
    <EmptyState
      title="Chưa có dữ liệu"
      description="Hãy tải tệp CSV ở trang Nhập dữ liệu. Danh sách sản phẩm hiện ra khi tệp được xử lý xong."
      action={<Link to="/tai-du-lieu" className="btn btn-filled">Tới trang Nhập dữ liệu</Link>}
    />
  );
}
