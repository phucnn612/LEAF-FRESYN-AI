import { useQuery } from "@tanstack/react-query";
import { Link, NavLink, Outlet, useOutletContext, useParams } from "react-router-dom";
import { getProducts, type ProductSummary } from "../api";
import { RESULTS_KEY, useActiveDataset, useScopeMismatch, type ResultScope } from "../lib/scope";
import Icon from "../components/Icon";
import { EmptyState, ErrorState, LoadingBlock, isNoDataError } from "../components/StateBlocks";
import StatusBadge from "../components/StatusBadge";
import { formatUnit } from "../lib/format";
import { displayName } from "./ProductsPage";

const tabClass = ({ isActive }: { isActive: boolean }) =>
  `inline-flex min-h-[var(--hit)] items-center rounded-md px-4 py-2 text-sm font-medium transition-colors hover:no-underline ${
    isActive
      ? "bg-surface font-semibold text-label-accent shadow-xs border border-separator"
      : "text-label-secondary hover:text-label-accent hover:bg-fill/50"
  }`;

/** Khung chung của các màn theo mặt hàng: tên, đơn vị và chuyển giữa Gợi ý nhập / Hết hàng. */
export default function ProductLayout() {
  const productId = Number(useParams().id);
  const products = useQuery({ queryKey: [...RESULTS_KEY, "products"], queryFn: ({ signal }) => getProducts({ signal }) });
  const active = useActiveDataset();
  useScopeMismatch(
    !!products.data && !!active.data &&
      (active.data.dataset_id !== products.data.dataset_id || active.data.active_run_id !== products.data.run_id),
  );

  const back = (
    <Link to="/san-pham" className="inline-flex min-h-[var(--hit)] items-center gap-1.5 text-sm font-medium text-label-secondary hover:text-label transition-colors hover:no-underline">
      <Icon name="back" size={16} />
      <span>Sản phẩm</span>
    </Link>
  );

  if (products.isPending) {
    return (
      <div className="space-y-4">
        {back}
        <LoadingBlock label="Đang đọc thông tin mặt hàng" />
      </div>
    );
  }

  if (products.isError) {
    return (
      <div className="space-y-4">
        {back}
        {isNoDataError(products.error) ? (
          <EmptyState
            title="Chưa có dữ liệu"
            description="Chưa có kết quả nào để xem. Hãy tải tệp CSV ở trang Nhập dữ liệu."
            action={<Link to="/tai-du-lieu" className="btn btn-filled">Tới trang Nhập dữ liệu</Link>}
          />
        ) : (
          <ErrorState error={products.error} onRetry={() => void products.refetch()} />
        )}
      </div>
    );
  }

  const scope: ResultScope = { datasetId: products.data.dataset_id, runId: products.data.run_id };
  const product = products.data.products.find((p) => p.product_id === productId);
  if (!product) {
    return (
      <div className="space-y-4">
        {back}
        <EmptyState
          title="Không tìm thấy mặt hàng"
          description="Mặt hàng này không có trong bộ dữ liệu đang dùng. Có thể dữ liệu vừa được thay bằng tệp mới."
          action={<Link to="/san-pham" className="btn btn-filled">Xem danh sách sản phẩm</Link>}
        />
      </div>
    );
  }

  return (
    <div className="max-w-[1240px] mx-auto space-y-6">
      <header>
        {back}
        <h1 className="t-large-title t-strong break-words">{displayName(product)}</h1>
        <p className="t-subhead mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-label-secondary">
          {product.name && <span>{product.product_code}</span>}
          <span>Đơn vị: {formatUnit(product.unit)}</span>
          <StatusBadge status={product.result_status} />
        </p>
      </header>

      <nav aria-label="Màn hình của mặt hàng" className="inline-flex gap-1 rounded-md bg-fill/70 p-1 border border-separator">
        <NavLink to={`/san-pham/${product.product_id}/goi-y`} className={tabClass}>Gợi ý nhập</NavLink>
        <NavLink to={`/san-pham/${product.product_id}/het-hang`} className={tabClass}>Hết hàng</NavLink>
      </nav>

      {/* key: đổi mặt hàng thì màn con dựng lại, không mang chi phí đang gõ sang mặt hàng khác. */}
      <Outlet
        key={`${scope.datasetId}-${scope.runId}-${product.product_id}`}
        context={{ product, scope } satisfies ProductContext}
      />
    </div>
  );
}

interface ProductContext {
  product: ProductSummary;
  scope: ResultScope;
}

export function useProductContext(): ProductContext {
  return useOutletContext<ProductContext>();
}
