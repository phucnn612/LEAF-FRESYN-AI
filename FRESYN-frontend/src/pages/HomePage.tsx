import { Link } from "react-router-dom";
import Icon from "../components/Icon";
import FresynHeroLogo from "../components/FresynHeroLogo";
import TeamCard from "../components/TeamCard";
import { TEAM_MEMBERS } from "../config/team";
import { useScrollReveal } from "../lib/useScrollReveal";

export default function HomePage() {
  const heroReveal = useScrollReveal<HTMLDivElement>(0);
  const simulationReveal = useScrollReveal<HTMLDivElement>(40);
  const problemReveal = useScrollReveal<HTMLDivElement>(40);
  const solutionReveal = useScrollReveal<HTMLDivElement>(80);
  const howReveal = useScrollReveal<HTMLDivElement>(40);
  const teamReveal = useScrollReveal<HTMLDivElement>(40);

  const scrollToSimulation = () => {
    const el = document.getElementById("mo-phong-quyet-dinh");
    if (el) {
      el.scrollIntoView({ behavior: "smooth" });
    }
  };

  return (
    <div className="w-full">
      {/* =========================================================================
          1. HERO SECTION — Bám sát 100% ảnh tham chiếu
          - Chiều cao chiếm toàn bộ màn hình đầu tiên (100svh dưới navbar)
          - Background: Nền ivory, các lớp sóng sage, rau củ quả tươi ở hai góc dưới
          - Logo: FRESYN chữ xanh lá đậm nổi bật với gradient, highlight và shadow
          - Mô tả: "Nền tảng AI dự báo nhu cầu và tối ưu nhập hàng cho bán lẻ thực phẩm tươi sống."
          - 3 Lợi ích: Dự báo nhu cầu chính xác | Tối ưu tồn kho | Giảm chi phí, tăng lợi nhuận
          - Cuộn xuống: Chuột máy tính, dòng chữ, mũi tên chuyển động nhẹ nhàng
          ========================================================================= */}
      <section
        ref={heroReveal.ref}
        className="relative w-full h-[calc(100svh-3.5rem)] sm:h-[calc(100svh-4rem)] min-h-[560px] max-h-[960px] flex flex-col justify-between items-center text-center overflow-hidden bg-[#F7F8F4] bg-cover bg-center bg-no-repeat select-none"
        style={{
          backgroundImage: "url('/hero-bg.jpg')",
          ...heroReveal.style,
        }}
      >
        {/* Khoảng đệm phía trên để cân bằng thị giác */}
        <div className="h-4 sm:h-8" aria-hidden="true" />

        {/* Cụm trung tâm: Logo, Mô tả, Ba lợi ích cân giữa theo chiều dọc */}
        <div className="flex flex-col items-center justify-center px-4 max-w-4xl mx-auto space-y-4 sm:space-y-6">
          {/* Main Logo: Điểm nhấn lớn nhất của Hero, vector SVG 100% siêu sắc nét trên Retina */}
          <div
            className="transition-all duration-700"
            style={{
              opacity: heroReveal.isVisible ? 1 : 0,
              transform: heroReveal.isVisible ? "scale(1) translateY(0)" : "scale(0.96) translateY(12px)",
              transitionDelay: "80ms",
            }}
          >
            <FresynHeroLogo className="w-[270px] sm:w-[360px] md:w-[430px] lg:w-[470px] h-auto mx-auto transition-transform duration-300 hover:scale-[1.015]" />
          </div>

          {/* Product Description */}
          <p
            className="text-base sm:text-xl lg:text-[1.325rem] font-medium text-[#122F27] leading-relaxed max-w-xl mx-auto text-balance transition-all duration-700"
            style={{
              opacity: heroReveal.isVisible ? 1 : 0,
              transform: heroReveal.isVisible ? "translateY(0)" : "translateY(12px)",
              transitionDelay: "180ms",
            }}
          >
            Nền tảng AI dự báo nhu cầu và tối ưu nhập hàng
            <br className="hidden sm:inline" /> cho bán lẻ thực phẩm tươi sống.
          </p>

          {/* Key Benefits: 3 Lợi ích theo hàng ngang tối giản */}
          <div
            className="pt-1 sm:pt-2 transition-all duration-700"
            style={{
              opacity: heroReveal.isVisible ? 1 : 0,
              transform: heroReveal.isVisible ? "translateY(0)" : "translateY(12px)",
              transitionDelay: "280ms",
            }}
          >
            {/* Vạch nhấn xanh ngọc nhỏ phía trên cụm lợi ích giống ảnh tham chiếu */}
            <div className="w-8 h-1 rounded-full bg-[#257B61] mx-auto mb-3 sm:mb-4 opacity-90" />

            <div className="flex flex-wrap sm:flex-nowrap items-center justify-center gap-3 sm:gap-6 text-xs sm:text-sm font-semibold text-[#122F27]">
              {/* Lợi ích 1 */}
              <div className="inline-flex items-center gap-2">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#257B61" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="shrink-0">
                  <circle cx="12" cy="12" r="10" />
                  <circle cx="12" cy="12" r="6" />
                  <circle cx="12" cy="12" r="2" />
                </svg>
                <span>Dự báo nhu cầu chính xác</span>
              </div>

              {/* Phân cách mảnh */}
              <div className="hidden sm:block h-4 w-px bg-[#257B61]/30" />

              {/* Lợi ích 2 */}
              <div className="inline-flex items-center gap-2">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#257B61" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="shrink-0">
                  <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z" />
                  <polyline points="3.27 6.96 12 12.01 20.73 6.96" />
                  <line x1="12" y1="22.08" x2="12" y2="12" />
                </svg>
                <span>Tối ưu tồn kho</span>
              </div>

              {/* Phân cách mảnh */}
              <div className="hidden sm:block h-4 w-px bg-[#257B61]/30" />

              {/* Lợi ích 3 */}
              <div className="inline-flex items-center gap-2">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#257B61" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="shrink-0">
                  <polyline points="23 6 13.5 15.5 8.5 10.5 1 18" />
                  <polyline points="17 6 23 6 23 12" />
                </svg>
                <span>Giảm chi phí, tăng lợi nhuận</span>
              </div>
            </div>
          </div>
        </div>

        {/* Scroll Indicator ở cuối Hero: Có animation nhẹ, bấm để cuộn mượt xuống section tiếp theo */}
        <button
          type="button"
          onClick={scrollToSimulation}
          className="pb-4 sm:pb-6 flex flex-col items-center cursor-pointer group bg-transparent border-0 outline-none transition-all duration-700"
          style={{
            opacity: heroReveal.isVisible ? 1 : 0,
            transform: heroReveal.isVisible ? "translateY(0)" : "translateY(10px)",
            transitionDelay: "380ms",
          }}
          aria-label="Cuộn xuống để khám phá bảng mô phỏng quyết định nhập hàng"
        >
          {/* Biểu tượng chuột máy tính với con lăn chuyển động */}
          <div className="relative w-5 h-8 rounded-full border-2 border-[#257B61]/80 flex justify-center pt-1.5 transition-colors group-hover:border-[#122F27]">
            <span className="w-1 h-2 rounded-full bg-[#257B61] animate-bounce" />
          </div>

          <span className="mt-2 text-[11px] sm:text-xs font-medium text-[#257B61] tracking-wide transition-colors group-hover:text-[#122F27]">
            Cuộn xuống để khám phá
          </span>

          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#257B61" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" className="mt-1 animate-bounce text-[#257B61]">
            <polyline points="7 10 12 15 17 10" />
          </svg>
        </button>
      </section>

      {/* =========================================================================
          CÁC SECTION NỘI DUNG CHÍNH (Được bọc trong container chuẩn mực)
          ========================================================================= */}
      <div className="page-container pt-4 sm:pt-6 pb-12 sm:pb-16 space-y-12 sm:space-y-16 lg:space-y-20">

        {/* =========================================================================
            2. SECTION MÔ PHỎNG QUYẾT ĐỊNH NHẬP HÀNG — Section riêng ngay sau Hero
            - Tối ưu trọn vẹn trong 1 viewport desktop/laptop (1440x900 & 1512x982)
            - Mở rộng container lên 1180px tạo trải nghiệm dashboard chuyên nghiệp, thoáng đãng
            - Thống nhất hệ thống chiều rộng và căn lề giữa 3 card chỉ số và bảng mô phỏng
            - Biểu đồ phân vị SVG mở rộng tương ứng, giữ nguyên tỷ lệ và độ sắc nét
            - Giữ nguyên số liệu, cấu trúc chi phí và đường phân vị Newsvendor
            ========================================================================= */}
        <section
          id="mo-phong-quyet-dinh"
          ref={simulationReveal.ref}
          style={simulationReveal.style}
          className={`${simulationReveal.className} space-y-3 sm:space-y-4 scroll-mt-14 sm:scroll-mt-16 max-w-[1180px] mx-auto w-full`}
        >
          {/* Tiêu đề section mô phỏng gọn gàng, căn giữa với chiều rộng vừa phải để đảm bảo khả năng đọc */}
          <div className="space-y-1 sm:space-y-1.5 text-center max-w-xl mx-auto">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-[#E4EDE6] px-3 py-0.5 text-[11px] font-semibold uppercase tracking-wider text-[#257B61]">
              <span className="size-1.5 rounded-full bg-[#257B61]" />
              Minh họa trực quan
            </span>
            <h2 className="text-xl sm:text-2xl lg:text-[1.75rem] font-bold tracking-tight text-[#122F27] text-balance leading-tight">
              Mô phỏng quyết định nhập hàng theo thời gian thực
            </h2>
            <p className="text-xs sm:text-sm text-label-secondary text-balance leading-relaxed">
              Cách FRESYN cân bằng chi phí dư và thiếu dựa trên phân phối nhu cầu thực tế của từng mặt hàng sau khi phục hồi nhu cầu bị che khuất.
            </p>
          </div>

          {/* Dải 3 chỉ số nền tảng khoa học — Sử dụng chung hệ thống chiều rộng, căn lề thống nhất với bảng mô phỏng */}
          <div className="grid grid-cols-3 gap-2.5 sm:gap-4 md:gap-5 w-full text-center">
            <div className="rounded-xl border border-separator/80 bg-surface py-2.5 px-3 sm:py-3 sm:px-4 lg:py-3.5 lg:px-6 shadow-2xs">
              <p className="text-lg sm:text-xl md:text-2xl font-bold tabular text-[#122F27]">50.000+</p>
              <p className="text-[11px] sm:text-xs text-label-secondary font-medium mt-0.5 truncate">Mẫu dữ liệu thực nghiệm</p>
            </div>
            <div className="rounded-xl border border-separator/80 bg-surface py-2.5 px-3 sm:py-3 sm:px-4 lg:py-3.5 lg:px-6 shadow-2xs">
              <p className="text-lg sm:text-xl md:text-2xl font-bold tabular text-[#257B61]">9 phân vị</p>
              <p className="text-[11px] sm:text-xs text-label-secondary font-medium mt-0.5 truncate">Dải ước lượng nhu cầu</p>
            </div>
            <div className="rounded-xl border border-separator/80 bg-surface py-2.5 px-3 sm:py-3 sm:px-4 lg:py-3.5 lg:px-6 shadow-2xs">
              <p className="text-lg sm:text-xl md:text-2xl font-bold tabular text-[#122F27]">Newsvendor</p>
              <p className="text-[11px] sm:text-xs text-label-secondary font-medium mt-0.5 truncate">Cân bằng tổn thất rủi ro</p>
            </div>
          </div>

          {/* Card Bảng Mô phỏng trung tâm — Ưu tiên diện tích hiển thị, tối ưu không gian dọc */}
          <div className="w-full">
            <div className="relative rounded-2xl border border-separator/80 bg-surface p-3.5 sm:p-5 lg:p-6 shadow-xs motion-card">
              {/* Header card gọn gàng */}
              <div className="flex items-center justify-between border-b border-separator/70 pb-2 sm:pb-2.5">
                <div className="flex items-center gap-2">
                  <span className="flex size-2 rounded-full bg-[#257B61] animate-pulse" />
                  <span className="text-xs sm:text-[13px] font-bold text-[#122F27] uppercase tracking-wider">
                    Mô phỏng quyết định nhập hàng
                  </span>
                </div>
                <span className="rounded-md bg-[#E4EDE6] px-2.5 py-0.5 text-[11px] sm:text-xs font-semibold text-[#257B61]">
                  Mã: FRESH-01
                </span>
              </div>

              {/* Thông tin mặt hàng thực nghiệm */}
              <div className="mt-2.5 sm:mt-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-1 border-b border-separator/60 pb-2 sm:pb-2.5 text-xs sm:text-[13px]">
                <span className="font-semibold text-[#122F27]">
                  Mặt hàng: Xà lách Lollo Bionda Đà Lạt (Túi 500g)
                </span>
                <span className="text-label-secondary">
                  Giá bán: <strong className="text-[#122F27]">32.000 đ</strong> · Giá vốn: <strong className="text-[#122F27]">18.000 đ</strong>
                </span>
              </div>

              {/* Dải 2 số đo kết quả nhập hàng */}
              <div className="mt-2.5 sm:mt-3 grid grid-cols-1 sm:grid-cols-2 gap-2.5 sm:gap-3.5">
                <div className="rounded-xl border border-separator/60 bg-[#F7F8F4] p-2.5 sm:p-3.5 transition-colors hover:border-[#257B61]/40">
                  <p className="text-xs text-label-secondary font-medium">Mức hàng khuyến nghị tối ưu</p>
                  <p className="mt-0.5 flex items-baseline gap-1 text-xl sm:text-2xl font-bold tabular text-[#122F27]">
                    42.0 <span className="text-xs font-medium text-label-secondary">kg</span>
                  </p>
                  <p className="text-[11px] sm:text-xs text-[#257B61] mt-0.5 font-semibold flex items-center gap-1">
                    <span className="size-1 rounded-full bg-[#257B61]" />
                    Khả năng đáp ứng nhu cầu: 75%
                  </p>
                </div>

                <div className="rounded-xl border border-separator/60 bg-[#F7F8F4] p-2.5 sm:p-3.5 transition-colors hover:border-[#257B61]/40">
                  <p className="text-xs text-label-secondary font-medium">Thông số chi phí đơn vị</p>
                  <p className="mt-0.5 text-xs sm:text-[13px] tabular font-medium text-label">
                    Chi phí dư: <span className="font-semibold text-[#C53B3B]">14.000 đ</span> · Chi phí thiếu: <span className="font-semibold text-[#D9730D]">14.000 đ</span>
                  </p>
                  <p className="text-[11px] sm:text-xs text-label-secondary mt-0.5 font-medium">
                    Tỷ số tới hạn: <span className="font-semibold text-[#122F27]">α = 0.50 → Điểm phân vị 75%</span>
                  </p>
                </div>
              </div>

              {/* Biểu đồ đường cong phân phối xác suất LightGBM Quantile — Mở rộng tương ứng theo chiều ngang, tỷ lệ chuẩn xác */}
              <div className="mt-2.5 sm:mt-3 rounded-xl border border-separator/60 bg-[#F7F8F4] p-2.5 sm:p-3.5 lg:p-4">
                <div className="flex items-center justify-between text-xs text-label-secondary mb-1.5 sm:mb-2 font-medium">
                  <span>Dải phân vị dự báo (P10 → P90)</span>
                  <span className="font-semibold text-[#122F27]">LightGBM Quantile Regression</span>
                </div>

                {/* Phiên bản Mobile (<640px): Tối ưu độ cao và khoảng cách chạm */}
                <svg viewBox="0 0 320 68" className="w-full overflow-visible sm:hidden" fill="none" aria-hidden="true">
                  <defs>
                    <linearGradient id="simCurveGradMobile" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#257B61" stopOpacity="0.25" />
                      <stop offset="100%" stopColor="#E4EDE6" stopOpacity="0.05" />
                    </linearGradient>
                  </defs>
                  <line x1="0" y1="56" x2="320" y2="56" stroke="#E0E6E1" strokeWidth="1" />
                  <line x1="0" y1="30" x2="320" y2="30" stroke="#E0E6E1" strokeWidth="1" strokeDasharray="3 3" />

                  {/* Vùng diện tích phân phối */}
                  <path
                    d="M10 56 Q60 54 100 40 T170 16 T230 35 T310 56 Z"
                    fill="url(#simCurveGradMobile)"
                    style={{
                      opacity: simulationReveal.isVisible ? 1 : 0,
                      transition: "opacity 600ms ease 300ms",
                    }}
                  />

                  {/* Đường cong phân phối */}
                  <path
                    d="M10 56 Q60 54 100 40 T170 16 T230 35 T310 56"
                    stroke="#257B61"
                    strokeWidth="2.2"
                    strokeLinecap="round"
                    style={{
                      strokeDasharray: 360,
                      strokeDashoffset: simulationReveal.isVisible ? 0 : 360,
                      transition: "stroke-dashoffset 900ms cubic-bezier(0.16, 1, 0.3, 1) 200ms",
                    }}
                  />

                  {/* Điểm phân vị 50% (trung vị) */}
                  <line
                    x1="170"
                    y1="16"
                    x2="170"
                    y2="56"
                    stroke="#8A9891"
                    strokeWidth="1.5"
                    strokeDasharray="2 2"
                    style={{
                      opacity: simulationReveal.isVisible ? 1 : 0,
                      transition: "opacity 400ms ease 500ms",
                    }}
                  />
                  <circle
                    cx="170"
                    cy="16"
                    r="3.5"
                    fill="#ffffff"
                    stroke="#8A9891"
                    strokeWidth="2"
                    style={{
                      opacity: simulationReveal.isVisible ? 1 : 0,
                      transition: "opacity 400ms ease 500ms",
                    }}
                  />

                  {/* Mức hàng tối ưu Newsvendor khuyến nghị */}
                  <line
                    x1="225"
                    y1="34"
                    x2="225"
                    y2="56"
                    stroke="#122F27"
                    strokeWidth="2"
                    style={{
                      opacity: simulationReveal.isVisible ? 1 : 0,
                      transition: "opacity 400ms ease 600ms",
                    }}
                  />
                  <circle
                    cx="225"
                    cy="34"
                    r="4.5"
                    fill="#122F27"
                    stroke="#ffffff"
                    strokeWidth="2"
                    style={{
                      opacity: simulationReveal.isVisible ? 1 : 0,
                      transition: "opacity 400ms ease 600ms",
                    }}
                  />
                </svg>

                {/* Phiên bản Desktop & Tablet (>=640px): Mở rộng toàn diện theo chiều ngang, tỷ lệ thanh thoát không méo hình */}
                <svg viewBox="0 0 960 70" className="hidden sm:block w-full overflow-visible" fill="none" aria-hidden="true">
                  <defs>
                    <linearGradient id="simCurveGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#257B61" stopOpacity="0.25" />
                      <stop offset="100%" stopColor="#E4EDE6" stopOpacity="0.05" />
                    </linearGradient>
                  </defs>
                  <line x1="0" y1="58" x2="960" y2="58" stroke="#E0E6E1" strokeWidth="1" />
                  <line x1="0" y1="34" x2="960" y2="34" stroke="#E0E6E1" strokeWidth="1" strokeDasharray="4 4" />

                  {/* Vùng diện tích phân phối */}
                  <path
                    d="M 40 58 C 240 58, 380 18, 510 18 C 590 18, 645 29, 675 35 C 735 47, 830 58, 920 58 L 920 58 L 40 58 Z"
                    fill="url(#simCurveGrad)"
                    style={{
                      opacity: simulationReveal.isVisible ? 1 : 0,
                      transition: "opacity 600ms ease 300ms",
                    }}
                  />

                  {/* Đường cong phân phối chuẩn C1-continuous */}
                  <path
                    d="M 40 58 C 240 58, 380 18, 510 18 C 590 18, 645 29, 675 35 C 735 47, 830 58, 920 58"
                    stroke="#257B61"
                    strokeWidth="2.2"
                    strokeLinecap="round"
                    style={{
                      strokeDasharray: 920,
                      strokeDashoffset: simulationReveal.isVisible ? 0 : 920,
                      transition: "stroke-dashoffset 900ms cubic-bezier(0.16, 1, 0.3, 1) 200ms",
                    }}
                  />

                  {/* Điểm phân vị 50% (trung vị: 36 kg) */}
                  <line
                    x1="510"
                    y1="18"
                    x2="510"
                    y2="58"
                    stroke="#8A9891"
                    strokeWidth="1.5"
                    strokeDasharray="3 3"
                    style={{
                      opacity: simulationReveal.isVisible ? 1 : 0,
                      transition: "opacity 400ms ease 500ms",
                    }}
                  />
                  <circle
                    cx="510"
                    cy="18"
                    r="3.5"
                    fill="#ffffff"
                    stroke="#8A9891"
                    strokeWidth="2"
                    style={{
                      opacity: simulationReveal.isVisible ? 1 : 0,
                      transition: "opacity 400ms ease 500ms",
                    }}
                  />

                  {/* Mức hàng tối ưu Newsvendor khuyến nghị (42 kg, alpha = 0.50 -> điểm phân vị 75%) */}
                  <line
                    x1="675"
                    y1="35"
                    x2="675"
                    y2="58"
                    stroke="#122F27"
                    strokeWidth="2"
                    style={{
                      opacity: simulationReveal.isVisible ? 1 : 0,
                      transition: "opacity 400ms ease 600ms",
                    }}
                  />
                  <circle
                    cx="675"
                    cy="35"
                    r="4.5"
                    fill="#122F27"
                    stroke="#ffffff"
                    strokeWidth="2"
                    style={{
                      opacity: simulationReveal.isVisible ? 1 : 0,
                      transition: "opacity 400ms ease 600ms",
                    }}
                  />
                </svg>

                {/* Nhãn phân vị Mobile */}
                <div className="flex justify-between items-center text-[11px] text-label-secondary mt-1.5 font-medium sm:hidden">
                  <span>10 kg (P10)</span>
                  <span className="text-[#8A9891]">Trung vị: 36 kg</span>
                  <span className="font-semibold text-[#122F27]">Khuyến nghị: 42 kg (α)</span>
                  <span>54 kg (P90)</span>
                </div>

                {/* Nhãn phân vị Desktop & Tablet: Căn gióng tọa độ chính xác dưới các điểm mốc đồ thị */}
                <div className="hidden sm:block relative w-full text-xs text-label-secondary mt-2 font-medium h-4">
                  <span className="absolute left-[4.17%] -translate-x-1/2">10 kg (P10)</span>
                  <span className="absolute left-[53.1%] -translate-x-1/2 text-[#8A9891]">Trung vị: 36 kg</span>
                  <span className="absolute left-[70.3%] -translate-x-1/2 font-semibold text-[#122F27]">Khuyến nghị: 42 kg (α)</span>
                  <span className="absolute left-[95.83%] -translate-x-1/2">54 kg (P90)</span>
                </div>
              </div>

              {/* Footer row: Mô tả bên trái và nút CTA bên phải cân đối trên 1 hàng */}
              <div className="mt-2.5 sm:mt-3 pt-2 sm:pt-2.5 border-t border-separator/60 flex flex-col sm:flex-row items-center justify-between gap-2">
                <p className="text-xs text-label-secondary text-center sm:text-left">
                  Mô hình cân bằng chi phí dư và thiếu theo dữ liệu phục hồi không bị che khuất.
                </p>
                <Link
                  to="/tai-du-lieu"
                  className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-[#122F27] hover:bg-[#1C3B34] text-white text-xs font-semibold transition-colors shadow-2xs hover:no-underline shrink-0"
                >
                  <span>Thử nghiệm với dữ liệu của bạn</span>
                  <Icon name="arrowRight" size={14} />
                </Link>
              </div>
            </div>
          </div>
        </section>

        {/* =========================================================================
            3. SECTION VẤN ĐỀ TRONG BÁN LẺ THỰC PHẨM TƯƠI SỐNG
            - Bố cục editorial 3 nghịch lý
            - Ngắt dòng cân đối hoàn hảo, không có chữ rớt dòng lẻ loi
            ========================================================================= */}
        <section className="space-y-8 border-t border-separator/80 pt-12">
          <div
            ref={problemReveal.ref}
            style={problemReveal.style}
            className={`${problemReveal.className} space-y-2.5 text-center max-w-3xl mx-auto`}
          >
            <span className="text-xs sm:text-sm font-semibold uppercase tracking-wider text-[#257B61]">
              Vấn đề trong bán lẻ thực phẩm tươi sống
            </span>
            <h2 className="text-2xl sm:text-3xl lg:text-[2.1rem] font-bold tracking-tight text-[#122F27] text-balance">
              Ba nghịch lý làm giảm biên lợi nhuận <span className="inline-block">của cửa hàng</span>
            </h2>
            <p className="text-base sm:text-lg text-label-secondary text-balance">
              Thực phẩm tươi sống có vòng đời ngắn, hạn sử dụng tính theo ngày{" "}
              <br className="hidden sm:inline" />
              và nhạy cảm cao với biến động thời gian.
            </p>
          </div>

          {/* 3 Thách thức cấu trúc gọn gàng, so le theo nhịp */}
          <div className="grid gap-5 md:grid-cols-3">
            <div
              className="group rounded-xl border border-separator/80 bg-surface p-6 shadow-2xs motion-card flex flex-col justify-between"
              style={{
                opacity: problemReveal.isVisible ? 1 : 0,
                transform: problemReveal.isVisible ? "translateY(0)" : "translateY(16px)",
                transition: "opacity 500ms cubic-bezier(0.16, 1, 0.3, 1) 0ms, transform 500ms cubic-bezier(0.16, 1, 0.3, 1) 0ms",
              }}
            >
              <div className="space-y-3.5">
                <div className="flex items-center justify-between">
                  <span className="inline-flex items-center justify-center rounded-md bg-[#FCF5E8] px-3 py-1 text-xs sm:text-sm font-bold text-[#D9730D] group-hover:scale-105 transition-transform duration-200">
                    01
                  </span>
                  <span className="text-xs font-medium text-label-tertiary">Dữ liệu bị méo mó</span>
                </div>
                <h3 className="text-lg font-bold text-[#122F27] group-hover:text-[#D9730D] transition-colors duration-200">
                  Nhu cầu thực tế bị che khuất
                </h3>
                <p className="text-sm sm:text-[0.9375rem] leading-relaxed text-label-secondary">
                  Khi hàng hết trên quầy vào giữa ngày, lượng bán sau đó bằng 0. Dữ liệu giao dịch truyền thống ghi nhận lượng bán thay vì nhu cầu thực, khiến mô hình ngộ nhận nhu cầu sụt giảm.
                </p>
              </div>
              <div className="mt-4 pt-3 border-t border-separator/60">
                <span className="inline-flex items-center text-xs sm:text-sm font-semibold text-[#D9730D]">
                  Hệ quả: Vòng lặp thiếu hàng kéo dài
                </span>
              </div>
            </div>

            <div
              className="group rounded-xl border border-separator/80 bg-surface p-6 shadow-2xs motion-card flex flex-col justify-between"
              style={{
                opacity: problemReveal.isVisible ? 1 : 0,
                transform: problemReveal.isVisible ? "translateY(0)" : "translateY(16px)",
                transition: "opacity 500ms cubic-bezier(0.16, 1, 0.3, 1) 90ms, transform 500ms cubic-bezier(0.16, 1, 0.3, 1) 90ms",
              }}
            >
              <div className="space-y-3.5">
                <div className="flex items-center justify-between">
                  <span className="inline-flex items-center justify-center rounded-md bg-[#FCEFEF] px-3 py-1 text-xs sm:text-sm font-bold text-[#C53B3B] group-hover:scale-105 transition-transform duration-200">
                    02
                  </span>
                  <span className="text-xs font-medium text-label-tertiary">Đánh đổi kinh tế</span>
                </div>
                <h3 className="text-lg font-bold text-[#122F27] group-hover:text-[#C53B3B] transition-colors duration-200">
                  Rủi ro kép: Tồn dư và Đứt hàng
                </h3>
                <p className="text-sm sm:text-[0.9375rem] leading-relaxed text-label-secondary">
                  Nhập thừa 1 bó rau dẫn tới hỏng hủy và mất trắng giá vốn (chi phí dư). Nhập thiếu dẫn đến mất biên lợi nhuận trực tiếp và làm khách hàng chuyển sang cửa hàng đối thủ (chi phí thiếu).
                </p>
              </div>
              <div className="mt-4 pt-3 border-t border-separator/60">
                <span className="inline-flex items-center text-xs sm:text-sm font-semibold text-[#C53B3B]">
                  Hệ quả: Xói mòn biên lợi nhuận ròng
                </span>
              </div>
            </div>

            <div
              className="group rounded-xl border border-separator/80 bg-surface p-6 shadow-2xs motion-card flex flex-col justify-between"
              style={{
                opacity: problemReveal.isVisible ? 1 : 0,
                transform: problemReveal.isVisible ? "translateY(0)" : "translateY(16px)",
                transition: "opacity 500ms cubic-bezier(0.16, 1, 0.3, 1) 180ms, transform 500ms cubic-bezier(0.16, 1, 0.3, 1) 180ms",
              }}
            >
              <div className="space-y-3.5">
                <div className="flex items-center justify-between">
                  <span className="inline-flex items-center justify-center rounded-md bg-[#E4EDE6] px-3 py-1 text-xs sm:text-sm font-bold text-[#257B61] group-hover:scale-105 transition-transform duration-200">
                    03
                  </span>
                  <span className="text-xs font-medium text-label-tertiary">Giới hạn sinh học</span>
                </div>
                <h3 className="text-lg font-bold text-[#122F27] group-hover:text-[#257B61] transition-colors duration-200">
                  Hạn sử dụng ngắn & nhạy cảm thời gian
                </h3>
                <p className="text-sm sm:text-[0.9375rem] leading-relaxed text-label-secondary">
                  Rau củ quả xuống cấp chất lượng sau 24-48 giờ. Quyết định đặt hàng không thể sửa sai bằng lưu kho dài hạn như hàng tiêu dùng thông thường, đòi hỏi độ chính xác theo từng ngày.
                </p>
              </div>
              <div className="mt-4 pt-3 border-t border-separator/60">
                <span className="inline-flex items-center text-xs sm:text-sm font-semibold text-[#257B61]">
                  Hệ quả: Áp lực xoay vòng tồn kho cao
                </span>
              </div>
            </div>
          </div>
        </section>

        {/* =========================================================================
            4. SECTION GIẢI PHÁP CỐT LÕI TỪ FRESYN — Khối Forest Green (#122F27)
            - 3 Mô-đun công nghệ giải quyết bài toán khoa học
            ========================================================================= */}
        <section className="rounded-2xl bg-[#122F27] text-white p-6 sm:p-10 lg:p-12 relative overflow-hidden shadow-lg">
          {/* Sóng contour SVG khoa học nhẹ nhàng */}
          <svg
            className="absolute inset-0 size-full pointer-events-none opacity-20 -z-0"
            viewBox="0 0 1000 500"
            preserveAspectRatio="none"
            fill="none"
            aria-hidden="true"
          >
            <path
              d="M-50 120 C180 80, 320 220, 560 160 C780 110, 890 230, 1050 180"
              stroke="#257B61"
              strokeWidth="1.5"
            />
            <path
              d="M-50 240 C160 210, 340 320, 580 270 C800 220, 930 330, 1050 300"
              stroke="#A8D5C2"
              strokeWidth="1.2"
              strokeDasharray="4 4"
            />
          </svg>

          <div className="relative space-y-8">
            <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4 border-b border-[#257B61]/30 pb-5">
              <div>
                <div className="inline-flex items-center gap-2 rounded-md bg-[#257B61]/30 border border-[#257B61]/50 px-3.5 py-1.5 text-xs sm:text-sm font-semibold uppercase tracking-wider text-[#A8D5C2]">
                  <span className="size-2 rounded-full bg-[#A8D5C2]" />
                  Giải pháp cốt lõi từ FRESYN
                </div>
                <h2 className="text-2xl sm:text-3xl lg:text-[2.1rem] font-bold tracking-tight text-white mt-2.5">
                  Phương pháp tiếp cận dựa trên bằng chứng khoa học
                </h2>
              </div>
              <span className="text-xs sm:text-sm text-[#D0DDD5] font-medium self-start sm:self-end">
                Mô hình học máy phân vị + Tối ưu hóa Newsvendor
              </span>
            </div>

            {/* 3 Trụ cột kỹ thuật */}
            <div className="grid gap-6 md:grid-cols-3">
              {/* Mô-đun A */}
              <div
                className="rounded-xl bg-[#1C3B34]/80 border border-[#257B61]/40 p-6 space-y-3.5 motion-card-dark"
                style={{
                  opacity: solutionReveal.isVisible ? 1 : 0,
                  transform: solutionReveal.isVisible ? "translateY(0)" : "translateY(16px)",
                  transition: "opacity 500ms cubic-bezier(0.16, 1, 0.3, 1) 0ms, transform 500ms cubic-bezier(0.16, 1, 0.3, 1) 0ms",
                }}
              >
                <div className="flex items-center justify-between">
                  <span className="rounded bg-[#257B61]/40 px-3 py-1 text-xs font-semibold text-[#A8D5C2]">
                    Mô-đun A
                  </span>
                  <span className="text-xs sm:text-sm font-mono text-[#D0DDD5]/90">d_t = y_t / τ_t</span>
                </div>
                <h3 className="text-lg font-bold text-white">
                  Phục hồi nhu cầu bị che khuất
                </h3>
                <p className="text-sm sm:text-[0.9375rem] leading-relaxed text-[#D0DDD5]">
                  Sử dụng nhịp độ bán thực tế trong các giờ mở bán để ước lượng lượng cầu tiềm năng bị bỏ lỡ khi quầy hết hàng, tái tạo lại chuỗi thời gian chân thực.
                </p>
              </div>

              {/* Mô-đun B */}
              <div
                className="rounded-xl bg-[#1C3B34]/80 border border-[#257B61]/40 p-6 space-y-3.5 motion-card-dark"
                style={{
                  opacity: solutionReveal.isVisible ? 1 : 0,
                  transform: solutionReveal.isVisible ? "translateY(0)" : "translateY(16px)",
                  transition: "opacity 500ms cubic-bezier(0.16, 1, 0.3, 1) 90ms, transform 500ms cubic-bezier(0.16, 1, 0.3, 1) 90ms",
                }}
              >
                <div className="flex items-center justify-between">
                  <span className="rounded bg-[#257B61]/40 px-3 py-1 text-xs font-semibold text-[#A8D5C2]">
                    Mô-đun B
                  </span>
                  <span className="text-xs sm:text-sm font-mono text-[#D0DDD5]/90">Pinball Loss</span>
                </div>
                <h3 className="text-lg font-bold text-white">
                  Dự báo chuỗi thời gian phân vị
                </h3>
                <p className="text-sm sm:text-[0.9375rem] leading-relaxed text-[#D0DDD5]">
                  Ứng dụng LightGBM với hàm mất mát Quantile để dự báo đồng thời 9 phân vị từ 10% đến 90%, phản ánh đầy đủ dải bất định của thị trường tươi sống.
                </p>
              </div>

              {/* Mô-đun C */}
              <div
                className="rounded-xl bg-[#1C3B34]/80 border border-[#257B61]/40 p-6 space-y-3.5 motion-card-dark"
                style={{
                  opacity: solutionReveal.isVisible ? 1 : 0,
                  transform: solutionReveal.isVisible ? "translateY(0)" : "translateY(16px)",
                  transition: "opacity 500ms cubic-bezier(0.16, 1, 0.3, 1) 180ms, transform 500ms cubic-bezier(0.16, 1, 0.3, 1) 180ms",
                }}
              >
                <div className="flex items-center justify-between">
                  <span className="rounded bg-[#257B61]/40 px-3 py-1 text-xs font-semibold text-[#A8D5C2]">
                    Mô-đun C
                  </span>
                  <span className="text-xs sm:text-sm font-mono text-[#D0DDD5]/90">α = c_u / (c_u + c_o)</span>
                </div>
                <h3 className="text-lg font-bold text-white">
                  Tối ưu hóa quyết định Newsvendor
                </h3>
                <p className="text-sm sm:text-[0.9375rem] leading-relaxed text-[#D0DDD5]">
                  Chuyển hóa dự báo nhu cầu thành số lượng đặt hàng tối ưu về mặt kinh tế, cân bằng chính xác chi phí tồn dư và chi phí cơ hội đứt hàng.
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* =========================================================================
            5. SECTION QUY TRÌNH KHÉP KÍN — 4 Bước liền mạch
            ========================================================================= */}
        <section className="space-y-8 border-t border-separator/80 pt-12">
          <div
            ref={howReveal.ref}
            style={howReveal.style}
            className={`${howReveal.className} relative space-y-2.5 text-center max-w-3xl mx-auto`}
          >
            <span className="text-xs sm:text-sm font-semibold uppercase tracking-wider text-[#257B61]">
              Quy trình khép kín
            </span>
            <h2 className="text-2xl sm:text-3xl lg:text-[2.1rem] font-bold tracking-tight text-[#122F27] text-balance">
              Từ dữ liệu thô đến quyết định <span className="inline-block">nhập hàng tối ưu</span>
            </h2>
            <p className="text-base sm:text-lg text-label-secondary text-balance">
              Bốn bước liền mạch được thiết kế để ứng dụng thực tế ngay tại cửa hàng bán lẻ.
            </p>
          </div>

          {/* Pipeline ngang có đường nối kết nối */}
          <div className="relative grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {/* Bước 1 */}
            <div className="rounded-xl border border-separator/80 bg-surface p-5 space-y-3 shadow-2xs motion-card">
              <div className="flex size-9 items-center justify-center rounded-lg bg-[#E4EDE6] text-[#257B61] font-bold text-sm">
                01
              </div>
              <h3 className="font-bold text-base text-[#122F27]">Tải lên dữ liệu</h3>
              <p className="text-xs sm:text-sm text-label-secondary leading-relaxed">
                Đưa vào file CSV doanh số bán hàng, tồn kho và các biến động giá theo định dạng chuẩn.
              </p>
            </div>

            {/* Bước 2 */}
            <div className="rounded-xl border border-separator/80 bg-surface p-5 space-y-3 shadow-2xs motion-card">
              <div className="flex size-9 items-center justify-center rounded-lg bg-[#E4EDE6] text-[#257B61] font-bold text-sm">
                02
              </div>
              <h3 className="font-bold text-base text-[#122F27]">Phục hồi nhu cầu</h3>
              <p className="text-xs sm:text-sm text-label-secondary leading-relaxed">
                Thuật toán tự động tái tạo chuỗi dữ liệu thực, lấp đầy các khoảng trống do hết hàng giữa ngày.
              </p>
            </div>

            {/* Bước 3 */}
            <div className="rounded-xl border border-separator/80 bg-surface p-5 space-y-3 shadow-2xs motion-card">
              <div className="flex size-9 items-center justify-center rounded-lg bg-[#E4EDE6] text-[#257B61] font-bold text-sm">
                03
              </div>
              <h3 className="font-bold text-base text-[#122F27]">Dự báo phân vị</h3>
              <p className="text-xs sm:text-sm text-label-secondary leading-relaxed">
                Mô hình LightGBM chạy suy luận trên 9 phân vị để lượng hóa xác suất rủi ro biến động.
              </p>
            </div>

            {/* Bước 4 */}
            <div className="rounded-xl border border-separator/80 bg-surface p-5 space-y-3 shadow-2xs motion-card">
              <div className="flex size-9 items-center justify-center rounded-lg bg-[#E4EDE6] text-[#257B61] font-bold text-sm">
                04
              </div>
              <h3 className="font-bold text-base text-[#122F27]">Khuyến nghị nhập hàng</h3>
              <p className="text-xs sm:text-sm text-label-secondary leading-relaxed">
                Tự động tính toán số lượng nhập hàng tối ưu theo lý thuyết Newsvendor cho từng mặt hàng.
              </p>
            </div>
          </div>
        </section>

        {/* =========================================================================
            6. SECTION ĐỘI NGŨ PHÁT TRIỂN — Chân dung chuẩn hóa studio
            ========================================================================= */}
        <section className="space-y-6 sm:space-y-7 border-t border-separator/80 pt-10 sm:pt-12 relative">
          <div
            ref={teamReveal.ref}
            style={teamReveal.style}
            className={`${teamReveal.className} space-y-2 text-center max-w-xl mx-auto`}
          >
            <span className="text-xs sm:text-sm font-semibold uppercase tracking-wider text-[#257B61]">
              Đội ngũ phát triển
            </span>
            <h2 className="text-2xl sm:text-3xl font-bold tracking-tight text-[#122F27]">
              Nhóm tác giả dự án FRESYN
            </h2>
            <p className="text-sm sm:text-base text-label-secondary">
              Được phát triển với tinh thần nghiên cứu ứng dụng công nghệ giải quyết bài toán thực tiễn trong ngành bán lẻ.
            </p>
          </div>

          {/* 3 Thành viên với chân dung chuẩn hóa studio, kích thước vừa vặn cân đối */}
          <div className="max-w-[820px] mx-auto grid gap-4 sm:gap-5 sm:grid-cols-2 lg:grid-cols-3 items-stretch w-full">
            {TEAM_MEMBERS.map((member, index) => (
              <TeamCard key={member.id} member={member} delay={index * 90} />
            ))}
          </div>
        </section>

        {/* =========================================================================
            7. FOOTER — Forest Green cao cấp (#122F27), điều hướng thực tế
            ========================================================================= */}
        <footer className="rounded-2xl bg-[#122F27] text-[#D0DDD5] p-8 sm:p-10 border border-[#257B61]/30 shadow-lg relative overflow-hidden">
          <div className="relative flex flex-col gap-6 sm:flex-row sm:items-center sm:justify-between">
            <div className="space-y-2">
              <div className="flex items-center gap-2.5">
                <div className="flex size-8 items-center justify-center rounded-lg bg-[#257B61] text-sm font-bold text-white shadow-xs">
                  F
                </div>
                <span className="font-bold text-white tracking-tight text-lg">FRESYN</span>
              </div>
              <p className="text-sm sm:text-base text-[#D0DDD5]/90 max-w-lg leading-relaxed">
                Hệ thống dự báo nhu cầu bán lẻ và hỗ trợ quyết định nhập hàng tối ưu bằng AI, hướng tới giảm thiểu thất thoát thực phẩm tươi sống.
              </p>
            </div>

            <div className="flex flex-wrap gap-x-6 gap-y-2 text-sm font-medium">
              <Link to="/" className="text-[#D0DDD5] hover:text-white transition-colors duration-200 hover:no-underline">
                Trang chủ
              </Link>
              <Link to="/tai-du-lieu" className="text-[#D0DDD5] hover:text-white transition-colors duration-200 hover:no-underline">
                Nhập dữ liệu
              </Link>
              <Link to="/san-pham" className="text-[#D0DDD5] hover:text-white transition-colors duration-200 hover:no-underline">
                Sản phẩm
              </Link>
            </div>
          </div>

          <div className="relative mt-8 border-t border-[#257B61]/30 pt-4 text-xs sm:text-sm text-[#8A9891]">
            <p>© 2026 Dự án FRESYN. Nghiên cứu và thực nghiệm dựa trên bộ dữ liệu FreshRetailNet-50K.</p>
          </div>
        </footer>

      </div>
    </div>
  );
}
