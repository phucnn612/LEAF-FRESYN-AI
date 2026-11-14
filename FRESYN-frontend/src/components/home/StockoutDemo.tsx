import { useState } from "react";
import { useElementWidth } from "../../lib/useElementWidth";

/** Ví dụ giả định: nhu cầu xà lách theo giờ (kg); quầy hết hàng lúc 14:30. */
const HOURS = [7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21];
const DEMAND = [1.4, 2.2, 2.9, 3.2, 3.8, 4.4, 3.6, 3.1, 2.8, 3.0, 3.9, 4.6, 3.8, 2.4, 1.2];
const SOLD_AT_14 = 1.8;
const STOCKOUT_HOUR = 14;

const BARS = HOURS.map((hour, i) => {
  const sold = hour < STOCKOUT_HOUR ? DEMAND[i] : hour === STOCKOUT_HOUR ? SOLD_AT_14 : 0;
  return { hour, sold, missed: DEMAND[i] - sold };
});
const TOTAL_SOLD = BARS.reduce((sum, bar) => sum + bar.sold, 0);
const TOTAL_DEMAND = DEMAND.reduce((sum, value) => sum + value, 0);

const kg = (value: number) => `${new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 }).format(value)} kg`;

const HEIGHT = 240;
const PAD = { top: 12, right: 4, bottom: 28, left: 4 };
const MAX = 5;

export default function StockoutDemo() {
  const [showMissed, setShowMissed] = useState(false);
  const [active, setActive] = useState<number | null>(null);
  const [ref, width] = useElementWidth<HTMLDivElement>();

  const plotW = Math.max(0, width - PAD.left - PAD.right);
  const plotH = HEIGHT - PAD.top - PAD.bottom;
  const slot = plotW / BARS.length;
  const barW = Math.max(6, Math.min(36, slot - 6));
  const base = PAD.top + plotH;
  const h = (value: number) => (value / MAX) * plotH;
  const stockoutX = PAD.left + (BARS.findIndex((bar) => bar.hour === STOCKOUT_HOUR) + 0.5) * slot;
  const showLabelEvery = slot < 30 ? 2 : 1;
  const activeBar = active === null ? null : BARS[active];

  return (
    <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_300px] lg:items-center lg:gap-12">
      <figure className="min-w-0">
        <div className="t-footnote mb-2 flex flex-wrap gap-x-5 gap-y-1 text-label-secondary">
          <span className="inline-flex items-center gap-1.5">
            <span aria-hidden="true" className="size-2.5 rounded-sm bg-[var(--viz-sold)]" /> Đã bán (sổ sách ghi)
          </span>
          {showMissed && (
            <span className="inline-flex items-center gap-1.5">
              <span aria-hidden="true" className="size-2.5 rounded-sm bg-[var(--viz-missed)]" /> Khách bị lỡ (ước tính)
            </span>
          )}
        </div>

        <div ref={ref} className="relative">
          {width > 0 && (
            <svg width={width} height={HEIGHT} className="block select-none" aria-hidden="true">
              {/* Dải nền đánh dấu khoảng hết hàng */}
              <rect x={stockoutX} y={PAD.top} width={PAD.left + plotW - stockoutX} height={plotH} className="fill-fill-secondary" />
              <text x={stockoutX + 8} y={PAD.top + 16} className="fill-label-secondary text-[12px] font-semibold">
                Hết hàng từ 14:30
              </text>

              <line x1={PAD.left} x2={PAD.left + plotW} y1={base} y2={base} className="stroke-separator" />

              {BARS.map((bar, i) => {
                const cx = PAD.left + (i + 0.5) * slot;
                const soldH = h(bar.sold);
                const missedH = h(bar.missed);
                const dim = active !== null && active !== i;
                return (
                  <g key={bar.hour} opacity={dim ? 0.45 : 1} style={{ transition: "opacity var(--dur-fast)" }}>
                    {soldH > 0 && <path d={topRounded(cx - barW / 2, base - soldH, barW, soldH, bar.missed > 0 && showMissed ? 0 : 4)} fill="var(--viz-sold)" />}
                    {missedH > 0 && (
                      <path
                        d={topRounded(cx - barW / 2, base - soldH - missedH - (soldH > 0 ? 2 : 0), barW, missedH, 4)}
                        fill="var(--viz-missed)"
                        style={{
                          transform: showMissed ? "scaleY(1)" : "scaleY(0)",
                          transformOrigin: "center bottom",
                          transformBox: "fill-box",
                          transition: `transform var(--dur-slow) var(--ease-spring) ${(i - 7) * 30}ms`,
                        }}
                      />
                    )}
                    {i % showLabelEvery === 0 && (
                      <text x={cx} y={HEIGHT - 8} textAnchor="middle" className="fill-label-secondary text-[12px] tabular-nums">
                        {bar.hour}h
                      </text>
                    )}
                    {/* Vùng rê chuột phủ cả cột */}
                    <rect
                      x={cx - slot / 2}
                      y={PAD.top}
                      width={slot}
                      height={plotH}
                      fill="transparent"
                      onPointerEnter={() => setActive(i)}
                      onPointerDown={() => setActive(i)}
                      onPointerLeave={() => setActive(null)}
                    />
                  </g>
                );
              })}
            </svg>
          )}

          {activeBar && (
            <div
              aria-hidden="true"
              className="t-footnote pointer-events-none absolute top-2 z-10 w-max rounded-[var(--radius-sm)] border border-separator bg-surface-elevated px-3 py-2 shadow-[var(--shadow-float)]"
              style={{ left: Math.min(Math.max(PAD.left + (active! + 0.5) * slot - 80, 0), Math.max(0, width - 170)) }}
            >
              <p className="font-semibold text-label">{activeBar.hour}:00 – {activeBar.hour + 1}:00</p>
              <p className="tabular text-label-secondary">Bán được {kg(activeBar.sold)}</p>
              {showMissed && activeBar.missed > 0 && <p className="tabular text-label-secondary">Khách bị lỡ ~{kg(activeBar.missed)}</p>}
            </div>
          )}
        </div>

        {/* Bảng cho trình đọc màn hình; bọc trong div vì bảng không co theo width 1px của sr-only. */}
        <div className="sr-only">
        <table>
          <caption>Lượng bán và lượng khách bị lỡ theo giờ, ví dụ giả định</caption>
          <thead>
            <tr><th scope="col">Giờ</th><th scope="col">Đã bán</th><th scope="col">Bị lỡ (ước tính)</th></tr>
          </thead>
          <tbody>
            {BARS.map((bar) => (
              <tr key={bar.hour}><td>{bar.hour}:00</td><td>{kg(bar.sold)}</td><td>{kg(bar.missed)}</td></tr>
            ))}
          </tbody>
        </table>
        </div>
      </figure>

      <div className="space-y-6">
        <dl className="grid grid-cols-2 gap-4 lg:grid-cols-1">
          <div>
            <dt className="t-footnote text-label-secondary">Sổ sách ghi bán</dt>
            <dd className="t-title-1 tabular font-semibold text-label">{kg(TOTAL_SOLD)}</dd>
          </div>
          <div>
            <dt className="t-footnote text-label-secondary">Khách thực sự cần</dt>
            <dd className="t-title-1 tabular font-semibold text-label-accent" aria-live="polite">
              {showMissed ? `~${kg(TOTAL_DEMAND)}` : "?"}
            </dd>
          </div>
        </dl>
        <button
          type="button"
          aria-pressed={showMissed}
          onClick={() => setShowMissed((value) => !value)}
          className={`btn w-full ${showMissed ? "btn-gray" : "btn-filled"}`}
        >
          {showMissed ? "Ẩn phần khách bị lỡ" : "Hiện phần khách bị lỡ"}
        </button>
        <p className="t-subhead text-label-secondary">
          Nếu chỉ nhìn sổ sách, ngày mai bạn sẽ lại nhập ít và lại hết hàng. FRESYN ước tính phần khách bị lỡ từ nhịp bán những giờ
          còn hàng.
        </p>
      </div>
    </div>
  );
}

/** Cột có hai góc trên bo tròn, đáy vuông nằm trên trục. */
function topRounded(x: number, y: number, w: number, height: number, r: number) {
  const radius = Math.min(r, w / 2, height);
  return `M${x},${y + height}V${y + radius}Q${x},${y} ${x + radius},${y}H${x + w - radius}Q${x + w},${y} ${x + w},${y + radius}V${y + height}Z`;
}
