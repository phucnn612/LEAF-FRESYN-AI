import { useId, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { getProducts, type ProductSummary, type ResultStatus } from "../api";
import { RESULTS_KEY, useActiveDataset, useScopeMismatch } from "../lib/scope";
import Icon from "../components/Icon";
import { EmptyState, ErrorState, LoadingBlock, isNoDataError } from "../components/StateBlocks";
import StatusBadge from "../components/StatusBadge";
import { formatDate, formatNumber, formatUnit } from "../lib/format";
import { normalize } from "../lib/text";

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

      {/* Bộ dữ liệu đang dùng: một hàng thông tin gọn, hành động đổi tệp ở cuối hàng */}
      {active.data && (
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2 rounded-[var(--radius-lg)] border border-separator bg-surface-elevated py-2 pl-3 pr-2">
          <span className="row-icon">
            <Icon name="document" size={20} />
          </span>
          <div className="min-w-0 flex-1">
            <p className="t-subhead truncate font-semibold text-label-accent">{active.data.file_name}</p>
            <p className="t-footnote tabular text-label-secondary">
              {formatNumber(active.data.summary.products)} mặt hàng · {formatNumber(active.data.summary.rows)} dòng ·{" "}
              {formatDate(active.data.summary.date_min)} – {formatDate(active.data.summary.date_max)}
            </p>
          </div>
          <Link to="/tai-du-lieu" className="btn btn-plain btn-sm">
            Đổi tệp CSV
          </Link>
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
                className="field w-auto cursor-pointer rounded-full pr-8"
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
              <ul className="list">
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
    <Link to={`/san-pham/${product.product_id}/goi-y`} className="row group py-3 [--inset:64px]">
      {/* Chữ cái đầu của tên giúp dò danh sách dài nhanh hơn, như danh bạ. */}
      <span className="row-icon" aria-hidden="true">
        {displayName(product).trim().charAt(0).toLocaleUpperCase("vi")}
      </span>
      <span className="min-w-0 flex-1">
        <span className="t-headline block break-words text-label-accent">{displayName(product)}</span>
        <span className="t-footnote tabular mt-0.5 flex flex-wrap items-center gap-x-1.5 text-label-secondary">
          {product.name && <span className="font-mono">{product.product_code}</span>}
          {product.name && <span aria-hidden="true">·</span>}
          <span>{formatUnit(product.unit)}</span>
          <span aria-hidden="true">·</span>
          <span>
            {formatNumber(product.observed_days)} ngày, {formatDate(product.date_min)} – {formatDate(product.date_max)}
          </span>
        </span>
        {/* Điện thoại: nhãn trạng thái xuống dòng dưới tên để tên hàng còn đủ chỗ. */}
        <span className="mt-1.5 block sm:hidden">
          <StatusBadge status={product.result_status} />
        </span>
      </span>
      {product.warnings.length > 0 && (
        <span className="inline-flex text-warning" title={`${product.warnings.length} lưu ý về dữ liệu`}>
          <Icon name="warning" size={18} />
          <span className="sr-only">Có {product.warnings.length} lưu ý về dữ liệu</span>
        </span>
      )}
      <span className="hidden sm:inline-flex">
        <StatusBadge status={product.result_status} />
      </span>
      <Icon
        name="chevron"
        size={16}
        className="text-label-tertiary transition-transform duration-200 group-hover:translate-x-0.5"
      />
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
