import { lazy, Suspense } from "react";
import { Link, NavLink, Navigate, Outlet, Route, Routes, useLocation } from "react-router-dom";
import { USE_FIXTURES } from "./config";
import { LoadingBlock } from "./components/StateBlocks";
import HomePage from "./pages/HomePage";
import UploadPage from "./pages/UploadPage";
import ProductsPage from "./pages/ProductsPage";
import ProductLayout from "./pages/ProductLayout";
// Màn hết hàng kéo theo Recharts: tải riêng khi người dùng mở, để các màn khác nhẹ hơn.
const StockoutsPage = lazy(() => import("./pages/StockoutsPage"));
import RecommendationPage from "./pages/RecommendationPage";
import ScenariosPage from "./pages/ScenariosPage";
import NotFoundPage from "./pages/NotFoundPage";

const navClass = ({ isActive }: { isActive: boolean }) =>
  `inline-flex min-h-9 items-center justify-center px-2 sm:px-4 py-1.5 rounded-lg text-xs sm:text-sm font-medium transition-all duration-200 ${
    isActive
      ? "bg-[#E4EDE6] text-[#122F27] font-semibold shadow-2xs"
      : "text-[#4D5A54] hover:text-[#122F27] hover:bg-[#E4EDE6]/60"
  } hover:no-underline`;

function Layout() {
  const location = useLocation();
  const isHome = location.pathname === "/";

  return (
    <div className="min-h-screen bg-[#F7F8F4] text-label flex flex-col">
      {/* Thanh điều hướng tối giản bám sát thiết kế: Nền ivory, logo FRESYN, active tab sage, nút Bắt đầu forest green */}
      <header className="sticky top-0 z-40 w-full border-b border-[#257B61]/15 bg-[#F7F8F4]/90 backdrop-blur-md transition-shadow">
        <div className="page-container flex h-14 sm:h-16 items-center justify-between">
          {/* Logo FRESYN bên trái */}
          <NavLink to="/" className="flex items-center gap-2.5 hover:no-underline group">
            <div className="flex size-7 sm:size-8 items-center justify-center rounded-lg bg-[#122F27] text-xs sm:text-sm font-bold text-white shadow-xs transition-transform group-hover:scale-105">
              F
            </div>
            <span className="font-bold text-base sm:text-lg tracking-tight text-[#122F27]">
              FRESYN
            </span>
          </NavLink>

          {/* Điều hướng ở giữa trang */}
          <nav aria-label="Điều hướng chính" className="hidden sm:flex items-center gap-1 md:gap-2">
            <NavLink to="/" end className={navClass}>Trang chủ</NavLink>
            <NavLink to="/tai-du-lieu" className={navClass}>Nhập dữ liệu</NavLink>
            <NavLink to="/san-pham" className={navClass}>Sản phẩm</NavLink>
          </nav>

          {/* Nút hành động chính bên phải */}
          <div className="flex items-center gap-3">
            <Link
              to="/tai-du-lieu"
              className="inline-flex items-center justify-center min-h-[36px] px-5 bg-[#122F27] hover:bg-[#1C3B34] text-white rounded-lg text-xs sm:text-sm font-medium shadow-xs transition-colors hover:no-underline"
            >
              Bắt đầu
            </Link>
          </div>
        </div>
        <nav aria-label="Điều hướng di động" className="page-container flex items-center gap-1 pb-2 sm:hidden">
          <NavLink to="/" end className={(state) => `${navClass(state)} flex-1`}>Trang chủ</NavLink>
          <NavLink to="/tai-du-lieu" className={(state) => `${navClass(state)} flex-1`}>Nhập dữ liệu</NavLink>
          <NavLink to="/san-pham" className={(state) => `${navClass(state)} flex-1`}>Sản phẩm</NavLink>
        </nav>
      </header>

      {isHome ? (
        <main className="w-full flex-1">
          {USE_FIXTURES && (
            <div className="page-container pt-3">
              <p className="t-footnote rounded-md border border-[#D2E4D7] bg-[#E9F3EC] p-2 text-xs text-[#142D27]">
                <strong>Chế độ thử nghiệm:</strong> Đang dùng dữ liệu giả lập.
              </p>
            </div>
          )}
          <Outlet />
        </main>
      ) : (
        <main className="page-container flex-1 pt-6 sm:pt-8 pb-[calc(var(--space-12)+var(--safe-b))]">
          {USE_FIXTURES && (
            <p className="t-footnote mb-5 rounded-md border border-[#D2E4D7] bg-[#E9F3EC] p-2.5 text-xs text-[#142D27]">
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
