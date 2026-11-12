import { lazy, Suspense } from "react";
import { NavLink, Navigate, Outlet, Route, Routes } from "react-router-dom";
import { USE_FIXTURES } from "./config";
import { LoadingBlock } from "./components/StateBlocks";
import UploadPage from "./pages/UploadPage";
import ProductsPage from "./pages/ProductsPage";
import ProductLayout from "./pages/ProductLayout";
// Màn hết hàng kéo theo Recharts: tải riêng khi người dùng mở, để các màn khác nhẹ hơn.
const StockoutsPage = lazy(() => import("./pages/StockoutsPage"));
import RecommendationPage from "./pages/RecommendationPage";
import ScenariosPage from "./pages/ScenariosPage";
import NotFoundPage from "./pages/NotFoundPage";

const navClass = ({ isActive }: { isActive: boolean }) =>
  `inline-flex min-h-[var(--hit)] items-center rounded-control px-4 t-callout ${
    isActive ? "bg-[var(--fill-tertiary)] t-strong text-label" : "text-label-secondary"
  } hover:no-underline`;

function Layout() {
  return (
    <div className="min-h-screen bg-surface-grouped">
      {/* Lớp điều hướng: capsule kính nổi, cách mép và tôn trọng safe area. */}
      <header className="sticky top-0 z-10 px-4 pt-[calc(var(--space-3)+var(--safe-t))]">
        <nav
          aria-label="Điều hướng chính"
          className="glass mx-auto flex max-w-5xl flex-wrap items-center gap-1 px-2 py-1"
        >
          <span className="t-headline px-3">FRESYN</span>
          <NavLink to="/tai-du-lieu" className={navClass}>Nhập dữ liệu</NavLink>
          <NavLink to="/san-pham" className={navClass}>Sản phẩm</NavLink>
        </nav>
      </header>
      <main className="mx-auto max-w-5xl px-4 pt-8 pb-[calc(var(--space-12)+var(--safe-b))]">
        {USE_FIXTURES && (
          <p className="t-footnote mb-6 text-label-secondary">
            Đang dùng dữ liệu giả. Thêm <code>?scenario=empty</code> hoặc <code>?scenario=error</code> vào địa chỉ để xem trạng thái rỗng và lỗi.
          </p>
        )}
        <Outlet />
      </main>
    </div>
  );
}

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Navigate to="/tai-du-lieu" replace />} />
        <Route path="/tai-du-lieu" element={<UploadPage />} />
        <Route path="/san-pham" element={<ProductsPage />} />
        <Route path="/san-pham/:id" element={<ProductLayout />}>
          <Route index element={<Navigate to="goi-y" replace />} />
          <Route path="goi-y" element={<RecommendationPage />} />
          <Route
            path="het-hang"
            element={
              <Suspense fallback={<LoadingBlock label="Đang mở phân tích hết hàng" lines={5} />}>
                <StockoutsPage />
              </Suspense>
            }
          />
          <Route path="kich-ban" element={<ScenariosPage />} />
        </Route>
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
