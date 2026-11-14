import { lazy, Suspense } from "react";
import { Link, NavLink, Navigate, Outlet, Route, Routes, useLocation } from "react-router-dom";
import { USE_FIXTURES } from "./config";
import { LoadingBlock } from "./components/StateBlocks";
import HomePage from "./pages/HomePage";
import UploadPage from "./pages/UploadPage";
import ProductsPage from "./pages/ProductsPage";
import OrderPage from "./pages/OrderPage";
import ProductLayout from "./pages/ProductLayout";
// Màn hết hàng kéo theo Recharts: tải riêng khi người dùng mở, để các màn khác nhẹ hơn.
const StockoutsPage = lazy(() => import("./pages/StockoutsPage"));
import RecommendationPage from "./pages/RecommendationPage";
import ScenariosPage from "./pages/ScenariosPage";
import NotFoundPage from "./pages/NotFoundPage";

const navClass = ({ isActive }: { isActive: boolean }) =>
  `inline-flex min-h-[var(--hit)] items-center justify-center px-2 sm:px-4 py-1.5 rounded-lg text-xs sm:text-sm font-medium transition-all duration-200 ${
    isActive
      ? "bg-fill-active text-label-accent font-semibold shadow-2xs"
      : "text-label-secondary hover:text-label-accent hover:bg-fill-active/60"
  } hover:no-underline`;

// Thanh tab cố định ở đáy màn hình điện thoại: ngón cái với tới được, header chỉ còn một dòng.
const tabClass = ({ isActive }: { isActive: boolean }) =>
  `flex min-h-[3.5rem] flex-1 flex-col items-center justify-center gap-0.5 border-t-2 px-1 text-center text-xs transition-colors hover:no-underline ${
    isActive
      ? "border-tint bg-fill-active/60 font-semibold text-label-accent"
      : "border-transparent font-medium text-label-secondary hover:text-label-accent"
  }`;

function Layout() {
  const location = useLocation();
  const isHome = location.pathname === "/";

  return (
    <div className="min-h-screen bg-surface text-label flex flex-col">
      {/* Thanh điều hướng tối giản bám sát thiết kế: Nền ivory, logo FRESYN, active tab sage, nút Bắt đầu forest green */}
      <header className="no-print sticky top-0 z-40 w-full border-b border-tint/15 bg-surface/90 backdrop-blur-md transition-shadow">
        <div className="page-container flex h-14 sm:h-16 items-center justify-between">
          {/* Logo FRESYN bên trái */}
          <NavLink to="/" className="flex min-h-[var(--hit)] items-center gap-2.5 hover:no-underline group">
            <div className="flex size-7 sm:size-8 items-center justify-center rounded-lg bg-tint-fill text-xs sm:text-sm font-bold text-white shadow-xs transition-transform group-hover:scale-105">
              F
            </div>
            <span className="font-bold text-base sm:text-lg tracking-tight text-label-accent">
              FRESYN
            </span>
          </NavLink>

          {/* Điều hướng ở giữa trang */}
          <nav aria-label="Điều hướng chính" className="hidden sm:flex items-center gap-1 md:gap-2">
            <NavLink to="/" end className={navClass}>Trang chủ</NavLink>
            <NavLink to="/tai-du-lieu" className={navClass}>Nhập dữ liệu</NavLink>
            <NavLink to="/don-nhap" className={navClass}>Đơn nhập</NavLink>
            <NavLink to="/san-pham" className={navClass}>Sản phẩm</NavLink>
          </nav>

          {/* Lời mời bắt đầu chỉ ở trang chủ; trang ứng dụng đã có hành động chính riêng */}
          {isHome && (
            <Link
              to="/tai-du-lieu"
              className="inline-flex items-center justify-center min-h-[var(--hit)] px-5 bg-tint-fill hover:bg-tint-fill-hover text-white rounded-lg text-xs sm:text-sm font-medium shadow-xs transition-colors hover:no-underline"
            >
              Bắt đầu
            </Link>
          )}
        </div>
      </header>

      <nav
        aria-label="Điều hướng di động"
        className="no-print fixed inset-x-0 bottom-0 z-40 flex border-t border-separator bg-surface pb-[var(--safe-b)] shadow-[var(--shadow-sheet)] sm:hidden"
      >
        <NavLink to="/" end className={tabClass}>Trang chủ</NavLink>
        <NavLink to="/tai-du-lieu" className={tabClass}>Nhập dữ liệu</NavLink>
        <NavLink to="/don-nhap" className={tabClass}>Đơn nhập</NavLink>
        <NavLink to="/san-pham" className={tabClass}>Sản phẩm</NavLink>
      </nav>

      {isHome ? (
        <main className="w-full flex-1 pb-[calc(3.5rem+var(--safe-b))] sm:pb-0">
          {USE_FIXTURES && (
            <div className="page-container pt-3">
              <p className="t-footnote rounded-md border border-accent-line bg-fill p-2 text-xs text-label-accent">
                <strong>Chế độ thử nghiệm:</strong> Đang dùng dữ liệu giả lập.
              </p>
            </div>
          )}
          <Outlet />
        </main>
      ) : (
        <main className="page-container flex-1 pt-6 sm:pt-8 pb-[calc(5.5rem+var(--safe-b))] sm:pb-[calc(var(--space-12)+var(--safe-b))]">
          {USE_FIXTURES && (
            <p className="no-print t-footnote mb-5 rounded-md border border-accent-line bg-fill p-2.5 text-xs text-label-accent">
              <strong>Chế độ thử nghiệm:</strong> Đang dùng dữ liệu giả lập. Thêm <code>?scenario=empty</code> hoặc <code>?scenario=error</code> vào URL để xem các trạng thái.
            </p>
          )}
          <Outlet />
        </main>
      )}
    </div>
  );
}

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<HomePage />} />
        <Route path="/tai-du-lieu" element={<UploadPage />} />
        <Route path="/don-nhap" element={<OrderPage />} />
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
