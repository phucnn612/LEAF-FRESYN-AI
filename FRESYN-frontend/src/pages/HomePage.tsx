import type { CSSProperties } from "react";
import { Link } from "react-router-dom";
import Icon from "../components/Icon";
import FresynHeroLogo from "../components/FresynHeroLogo";
import TeamCard from "../components/TeamCard";
import { TEAM_MEMBERS } from "../config/team";
import { useScrollReveal } from "../lib/useScrollReveal";
import OrderSimulator from "../components/home/OrderSimulator";
import StockoutDemo from "../components/home/StockoutDemo";

export default function HomePage() {
  const heroReveal = useScrollReveal<HTMLDivElement>(0);
  const simulationReveal = useScrollReveal<HTMLDivElement>(40);
  const stockoutReveal = useScrollReveal<HTMLDivElement>(40);
  const resultReveal = useScrollReveal<HTMLDivElement>(40);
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
          - 3 Lợi ích: Thấy cả khách bị lỡ | Biết trước ngày mai bán được bao nhiêu | Chọn mức hàng theo chi phí của bạn
          - Cuộn xuống: Chuột máy tính, dòng chữ, mũi tên chuyển động nhẹ nhàng
          ========================================================================= */}
      <section
        ref={heroReveal.ref}
        className="relative w-full h-[calc(100svh-6.25rem)] sm:h-[calc(100svh-4rem)] min-h-[560px] max-h-[960px] flex flex-col justify-between items-center text-center overflow-hidden bg-surface bg-cover bg-center bg-no-repeat select-none"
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
            className="text-base sm:text-xl lg:text-[1.325rem] font-medium text-forest leading-relaxed max-w-xl mx-auto text-balance transition-all duration-700"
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
            <div className="w-8 h-1 rounded-full bg-tint mx-auto mb-3 sm:mb-4 opacity-90" />

            <div className="flex flex-wrap sm:flex-nowrap items-center justify-center gap-3 sm:gap-6 text-xs sm:text-sm font-semibold text-forest">
              {/* Lợi ích 1 */}
              <div className="inline-flex items-center gap-2">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="shrink-0 stroke-forest">
                  <circle cx="12" cy="12" r="10" />
                  <circle cx="12" cy="12" r="6" />
                  <circle cx="12" cy="12" r="2" />
                </svg>
                <span>Thấy cả khách bị lỡ khi hết hàng</span>
              </div>

              {/* Phân cách mảnh */}
              <div className="hidden sm:block h-4 w-px bg-tint/30" />

              {/* Lợi ích 2 */}
              <div className="inline-flex items-center gap-2">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="shrink-0 stroke-forest">
                  <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z" />
                  <polyline points="3.27 6.96 12 12.01 20.73 6.96" />
                  <line x1="12" y1="22.08" x2="12" y2="12" />
                </svg>
                <span>Biết trước ngày mai bán được bao nhiêu</span>
              </div>

              {/* Phân cách mảnh */}
              <div className="hidden sm:block h-4 w-px bg-tint/30" />

              {/* Lợi ích 3 */}
              <div className="inline-flex items-center gap-2">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="shrink-0 stroke-forest">
                  <polyline points="23 6 13.5 15.5 8.5 10.5 1 18" />
                  <polyline points="17 6 23 6 23 12" />
                </svg>
                <span>Chọn mức hàng theo chi phí của bạn</span>
              </div>
            </div>
          </div>
        </div>

        {/* Scroll Indicator ở cuối Hero: Có animation nhẹ, bấm để cuộn mượt xuống section tiếp theo */}
        <button
          type="button"
          onClick={scrollToSimulation}
          className="pb-4 sm:pb-6 flex flex-col items-center cursor-pointer group bg-transparent border-0 transition-all duration-700"
          style={{
            opacity: heroReveal.isVisible ? 1 : 0,
            transform: heroReveal.isVisible ? "translateY(0)" : "translateY(10px)",
            transitionDelay: "380ms",
          }}
          aria-label="Cuộn xuống để thử chọn mức nhập hàng"
        >
          {/* Biểu tượng chuột máy tính với con lăn chuyển động */}
          <div className="relative w-5 h-8 rounded-full border-2 border-tint/80 flex justify-center pt-1.5 transition-colors group-hover:border-tint-fill">
            <span className="w-1 h-2 rounded-full bg-tint motion-safe:animate-bounce" />
          </div>

          <span className="mt-2 text-[11px] sm:text-xs font-medium text-forest tracking-wide transition-colors group-hover:text-forest">
            Cuộn xuống để khám phá
          </span>

          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" className="mt-1 motion-safe:animate-bounce text-forest stroke-forest">
            <polyline points="7 10 12 15 17 10" />
          </svg>
        </button>
      </section>

      {/* =========================================================================
          PHẦN DƯỚI TRANG CHỦ — các tile tràn viền xen kẽ nền trắng / nền giấy / xanh rừng.
          Nói bằng lợi ích cho chủ cửa hàng; không đưa công thức hay tên mô hình.
          ========================================================================= */}

      {/* 2. Thử chọn mức nhập */}
      <section id="mo-phong-quyet-dinh" className="scroll-mt-16 bg-surface-elevated py-20 sm:py-28" aria-labelledby="sim-title">
        <div className="page-container">
          <SectionHeader
            reveal={simulationReveal}
            eyebrow="Thử ngay"
            titleId="sim-title"
            title="Kéo thanh trượt, xem nên nhập bao nhiêu."
            lead="Cho biết dư và thiếu hàng làm bạn mất bao nhiêu, FRESYN chọn mức nhập ít thất thoát nhất."
          />
          <div
            className="mx-auto mt-12 max-w-[1180px] rounded-[var(--radius-xl)] bg-surface p-5 sm:p-8 lg:p-10"
            style={stagger(simulationReveal.isVisible, 120)}
          >
            <OrderSimulator />
          </div>
        </div>
      </section>

      {/* 3. Hết hàng giữa ngày che mất nhu cầu thật */}
      <section className="bg-surface py-20 sm:py-28" aria-labelledby="stockout-title">
        <div className="page-container">
          <SectionHeader
            reveal={stockoutReveal}
            eyebrow="Điều sổ sách không cho bạn thấy"
            titleId="stockout-title"
            title="Hết hàng lúc 2 giờ chiều không có nghĩa khách chỉ cần chừng đó."
            lead="Sau khi quầy trống, sổ sách ghi bán bằng không, dù khách vẫn đến mua."
          />
          <div
            className="mx-auto mt-12 max-w-[1180px] rounded-[var(--radius-xl)] border border-separator bg-surface-elevated p-5 sm:p-8 lg:p-10"
            style={stagger(stockoutReveal.isVisible, 120)}
          >
            <StockoutDemo />
          </div>
        </div>
      </section>

      {/* 4. Kết quả nhận được — tile xanh rừng, giữ nguyên màu ở cả nền sáng và tối */}
      <section className="bg-forest py-20 text-white sm:py-28" aria-labelledby="result-title">
        <div
          ref={resultReveal.ref}
          className="page-container grid items-center gap-12 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)] lg:gap-16"
        >
          <div style={stagger(resultReveal.isVisible, 0)}>
            <p className="eyebrow text-on-dark-accent">Mỗi sáng</p>
            <h2 id="result-title" className="t-display mt-3 text-white">
              Một danh sách nhập hàng, sẵn sàng gửi đi.
            </h2>
            <p className="t-lead mt-4 max-w-[34ch] text-on-dark-secondary">
              Mở máy là thấy nên nhập bao nhiêu cho từng mặt hàng ngày mai.
            </p>
            <ul className="t-callout mt-8 space-y-3 text-on-dark-secondary">
              {[
                "In ra hoặc tải tệp gửi nhà cung cấp",
                "Đặt chi phí một lần cho nhiều mặt hàng",
                "Báo trước mặt hàng chưa đủ dữ liệu",
              ].map((item) => (
                <li key={item} className="flex items-start gap-3">
                  <span className="mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-full bg-tint text-white">
                    <Icon name="check" size={13} />
                  </span>
                  {item}
                </li>
              ))}
            </ul>
            <Link to="/don-nhap" className="t-headline mt-8 inline-flex min-h-[var(--hit)] items-center gap-1 text-on-dark-accent hover:text-white">
              Xem đơn nhập
              <Icon name="chevron" size={16} />
            </Link>
          </div>

          {/* Bản minh họa danh sách nhập hàng */}
          <div
            className="rounded-[var(--radius-xl)] bg-forest-raised p-3 sm:p-4"
            style={stagger(resultReveal.isVisible, 150)}
            role="img"
            aria-label="Minh họa đơn nhập ngày mai: xà lách 42 kg, cà chua 61 kg, dưa leo 27 kg, rau muống 38 bó"
          >
            <div className="flex items-center justify-between px-3 py-2">
              <p className="t-headline text-white">Đơn nhập ngày mai</p>
              <span className="t-footnote rounded-full bg-white/10 px-3 py-1 text-on-dark-secondary">Ví dụ</span>
            </div>
            <ul className="mt-2 overflow-hidden rounded-[var(--radius-lg)] bg-white/[0.06]">
              {SAMPLE_ORDER.map((item, index) => (
                <li
                  key={item.name}
                  className={`flex items-center gap-3 px-4 py-3.5 ${index ? "border-t border-white/10" : ""}`}
                >
                  <span className="flex size-9 shrink-0 items-center justify-center rounded-[var(--radius-sm)] bg-white/10 font-semibold text-white">
                    {item.name.charAt(0)}
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="t-subhead block font-semibold text-white">{item.name}</span>
                    <span className="mt-1.5 block h-1.5 overflow-hidden rounded-full bg-white/10">
                      <span
                        className="block h-full rounded-full bg-on-dark-accent"
                        style={{
                          width: resultReveal.isVisible ? `${(item.qty / 70) * 100}%` : "0%",
                          transition: `width 900ms var(--ease-out) ${300 + index * 100}ms`,
                        }}
                      />
                    </span>
                  </span>
                  <span className="tabular text-right text-white">
                    <span className="t-title-3 font-semibold">{item.qty}</span>{" "}
                    <span className="t-footnote text-on-dark-secondary">{item.unit}</span>
                  </span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      {/* 5. Bốn bước và lời mời bắt đầu */}
      <section className="bg-surface-elevated py-20 sm:py-28" aria-labelledby="how-title">
        <div className="page-container">
          <SectionHeader
            reveal={howReveal}
            eyebrow="Bắt đầu trong vài phút"
            titleId="how-title"
            title="Bốn bước, từ tệp bán hàng đến đơn nhập."
            lead="Không cần cài đặt, không cần biết về dữ liệu."
          />

          <ol className="mx-auto mt-14 grid max-w-[1180px] gap-10 sm:grid-cols-2 lg:grid-cols-4 lg:gap-6">
            {STEPS.map((step, index) => (
              <li key={step.title} style={stagger(howReveal.isVisible, 120 + index * 80)}>
                <div className="flex items-center gap-3">
                  <span className="t-headline tabular flex size-10 shrink-0 items-center justify-center rounded-full bg-tint-fill text-on-tint">
                    {index + 1}
                  </span>
                  {index < STEPS.length - 1 && <span aria-hidden="true" className="hidden h-px flex-1 bg-separator lg:block" />}
                </div>
                <h3 className="t-headline mt-5 text-label-accent">{step.title}</h3>
                <p className="t-subhead mt-2 text-label-secondary">{step.body}</p>
              </li>
            ))}
          </ol>

          <div className="mt-16 flex flex-wrap items-center justify-center gap-x-6 gap-y-4">
            <Link to="/tai-du-lieu" className="btn btn-filled btn-lg btn-pill">
              Bắt đầu nhập dữ liệu
            </Link>
            <a href="/Mau-CSV-0.1.csv" download className="t-headline inline-flex min-h-[var(--hit)] items-center gap-1 text-tint">
              Tải tệp CSV mẫu
              <Icon name="chevron" size={16} />
            </a>
          </div>
        </div>
      </section>

      {/* 6. Đội ngũ phát triển */}
      <section className="bg-surface py-20 sm:py-28" aria-labelledby="team-title">
        <div className="page-container">
          <SectionHeader
            reveal={teamReveal}
            eyebrow="Đội ngũ phát triển"
            titleId="team-title"
            title="Nhóm tác giả dự án FRESYN."
            lead="Nghiên cứu ứng dụng công nghệ cho bài toán thực tế của ngành bán lẻ."
          />

          <div className="mx-auto mt-12 grid max-w-[960px] gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {TEAM_MEMBERS.map((member, index) => (
              <TeamCard key={member.id} member={member} style={stagger(teamReveal.isVisible, 120 + index * 90)} />
            ))}
          </div>
        </div>
      </section>

      {/* 7. Chân trang: nền giấy, chữ nhỏ, liên kết xếp theo nhóm */}
      <footer className="border-t border-separator bg-surface">
        <div className="page-container t-footnote py-10 text-label-secondary">
          <div className="flex flex-col gap-8 sm:flex-row sm:justify-between">
            <div className="max-w-sm">
              <p className="flex items-center gap-2 text-label-accent">
                <span aria-hidden="true" className="flex size-7 items-center justify-center rounded-[var(--radius-xs)] bg-tint-fill text-xs font-bold text-white">
                  F
                </span>
                <span className="t-headline">FRESYN</span>
              </p>
              <p className="mt-3">
                Dự báo nhu cầu và hỗ trợ quyết định nhập hàng cho bán lẻ thực phẩm tươi sống, hướng tới giảm thất thoát.
              </p>
            </div>

            <nav aria-label="Liên kết chân trang" className="grid grid-cols-2 gap-x-12 gap-y-2 sm:grid-cols-[auto_auto]">
              <div className="space-y-2">
                <p className="font-semibold text-label">Ứng dụng</p>
                <FooterLink to="/tai-du-lieu">Nhập dữ liệu</FooterLink>
                <FooterLink to="/don-nhap">Đơn nhập</FooterLink>
                <FooterLink to="/san-pham">Sản phẩm</FooterLink>
              </div>
              <div className="space-y-2">
                <p className="font-semibold text-label">Tài nguyên</p>
                <FooterLink to="/">Trang chủ</FooterLink>
                <a href="/Mau-CSV-0.1.csv" download className="block text-label-secondary hover:text-label">
                  Tệp CSV mẫu
                </a>
              </div>
            </nav>
          </div>

          <p className="mt-8 border-t border-separator pt-4">
            © 2026 Dự án FRESYN. Dữ liệu nghiên cứu: Dingdong-Inc, FreshRetailNet-50K (CC BY 4.0).
          </p>
        </div>
      </footer>
    </div>
  );
}

type Reveal = ReturnType<typeof useScrollReveal<HTMLDivElement>>;

/** Đầu mỗi tile: nhãn nhỏ, tiêu đề lớn, một câu phụ, căn giữa. */
function SectionHeader({
  reveal,
  eyebrow,
  titleId,
  title,
  lead,
}: {
  reveal: Reveal;
  eyebrow: string;
  titleId: string;
  title: string;
  lead: string;
}) {
  return (
    <div ref={reveal.ref} style={reveal.style} className={`${reveal.className} mx-auto max-w-3xl text-center`}>
      <p className="eyebrow">{eyebrow}</p>
      <h2 id={titleId} className="t-display mt-3 text-label-accent">{title}</h2>
      <p className="t-lead mx-auto mt-4 max-w-[36ch] text-label-secondary">{lead}</p>
    </div>
  );
}

function FooterLink({ to, children }: { to: string; children: string }) {
  return (
    <Link to={to} className="block text-label-secondary hover:text-label">
      {children}
    </Link>
  );
}

/** Hiện dần khi tile vào khung nhìn: mờ → rõ, dịch lên 24px, phóng nhẹ. Giảm chuyển động thì hiện ngay. */
function stagger(visible: boolean, delay: number): CSSProperties {
  return {
    opacity: visible ? 1 : 0,
    transform: visible ? "none" : "translateY(24px) scale(0.98)",
    transition: `opacity var(--dur-reveal) var(--ease-out) ${delay}ms, transform var(--dur-reveal) var(--ease-out) ${delay}ms`,
  };
}

const SAMPLE_ORDER = [
  { name: "Xà lách", qty: 42, unit: "kg" },
  { name: "Cà chua", qty: 61, unit: "kg" },
  { name: "Dưa leo", qty: 27, unit: "kg" },
  { name: "Rau muống", qty: 38, unit: "bó" },
];

const STEPS = [
  { title: "Tải tệp bán hàng", body: "Xuất lịch sử bán theo ngày từ máy bán hàng, lưu thành tệp CSV." },
  { title: "FRESYN phân tích", body: "Tự tính phần khách bị lỡ khi hết hàng và dự báo ngày mai, thường chưa tới một phút." },
  { title: "Nhập chi phí", body: "Cho biết mỗi kg dư và mỗi kg thiếu làm bạn mất bao nhiêu." },
  { title: "Nhận đơn nhập", body: "Xem, in hoặc tải danh sách nên nhập cho từng mặt hàng." },
];
