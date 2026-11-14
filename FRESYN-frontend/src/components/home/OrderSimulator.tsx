import { useId, useState, type PointerEvent } from "react";
import { useElementWidth } from "../../lib/useElementWidth";

/** Ví dụ giả định: lượng bán một ngày của mỗi mặt hàng dao động quanh `mean`, độ rộng `sd` (kg). */
const PRODUCTS = [
  { key: "xa-lach", name: "Xà lách", mean: 36, sd: 10, over: 7000, under: 21000 },
  { key: "ca-chua", name: "Cà chua", mean: 58, sd: 14, over: 9000, under: 12000 },
  { key: "dua-leo", name: "Dưa leo", mean: 24, sd: 7, over: 6000, under: 8000 },
] as const;

const COST_MIN = 1000;
const COST_MAX = 40000;
const COST_STEP = 1000;

const money = new Intl.NumberFormat("vi-VN");
const formatMoney = (value: number) => `${money.format(Math.round(value / 100) * 100)} đ`;
const formatKg = (value: number) => `${new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 }).format(value)} kg`;

// Phân phối chuẩn: mật độ, xác suất tích lũy (xấp xỉ Abramowitz–Stegun 7.1.26) và nghịch đảo bằng chia đôi.
const pdf = (z: number) => Math.exp((-z * z) / 2) / Math.sqrt(2 * Math.PI);
function cdf(z: number) {
  const x = Math.abs(z) / Math.SQRT2;
  const t = 1 / (1 + 0.3275911 * x);
  const erf = 1 - ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x);
  return z >= 0 ? (1 + erf) / 2 : (1 - erf) / 2;
}
function inverseCdf(p: number) {
  let lo = -6;
  let hi = 6;
  for (let i = 0; i < 60; i++) {
    const mid = (lo + hi) / 2;
    if (cdf(mid) < p) lo = mid;
    else hi = mid;
  }
  return (lo + hi) / 2;
}

/** Kết quả trung bình mỗi ngày khi nhập `qty` kg. */
function outcome(qty: number, mean: number, sd: number, over: number, under: number) {
  const z = (qty - mean) / sd;
  const leftover = (qty - mean) * cdf(z) + sd * pdf(z);
  const shortage = leftover - (qty - mean);
  return { enough: cdf(z), leftover, shortage, loss: over * leftover + under * shortage };
}

export default function OrderSimulator() {
  const [productKey, setProductKey] = useState<(typeof PRODUCTS)[number]["key"]>("xa-lach");
  const product = PRODUCTS.find((item) => item.key === productKey)!;
  const [costs, setCosts] = useState<{ over: number; under: number }>({ over: product.over, under: product.under });
  const overId = useId();
  const underId = useId();

  const pickProduct = (key: (typeof PRODUCTS)[number]["key"]) => {
    const next = PRODUCTS.find((item) => item.key === key)!;
    setProductKey(key);
    setCosts({ over: next.over, under: next.under });
  };

  const { mean, sd } = product;
  const qty = Math.round(mean + sd * inverseCdf(costs.under / (costs.under + costs.over)));
  const result = outcome(qty, mean, sd, costs.over, costs.under);
  const naive = outcome(mean, mean, sd, costs.over, costs.under);
  const saving = naive.loss - result.loss;

  return (
    <div className="grid gap-8 lg:grid-cols-[340px_minmax(0,1fr)] lg:gap-12">
      {/* Điều khiển */}
      <div className="space-y-7">
        <div>
          <p className="t-subhead font-semibold text-label">Mặt hàng</p>
          <div role="group" aria-label="Chọn mặt hàng ví dụ" className="segmented mt-2 w-full [&>button]:flex-1">
            {PRODUCTS.map((item) => (
              <button key={item.key} type="button" aria-pressed={item.key === productKey} onClick={() => pickProduct(item.key)}>
                {item.name}
              </button>
            ))}
          </div>
        </div>

        <CostSlider
          id={overId}
          label="Mỗi kg dư phải bỏ, bạn mất"
          value={costs.over}
          onChange={(over) => setCosts((current) => ({ ...current, over }))}
        />
        <CostSlider
          id={underId}
          label="Mỗi kg thiếu, bạn mất phần lãi"
          value={costs.under}
          onChange={(under) => setCosts((current) => ({ ...current, under }))}
        />

        <p className="t-footnote text-label-secondary">
          Thiếu hàng càng đắt so với dư hàng, mức nên nhập càng cao. Ví dụ giả định, không phải số liệu cửa hàng.
        </p>
      </div>

      {/* Kết quả */}
      <div className="min-w-0">
        <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-4" aria-live="polite">
          <div>
            <p className="t-subhead text-label-secondary">Nên nhập {product.name.toLowerCase()}</p>
            <p className="tabular flex items-baseline gap-2 text-label-accent">
              <span className="text-[3.5rem] font-semibold leading-none tracking-[-0.03em] sm:text-[4.5rem]">{qty}</span>
              <span className="t-title-3 text-label-secondary">kg</span>
            </p>
          </div>
          <dl className="grid grid-cols-3 gap-x-6 gap-y-1 text-left">
            <Metric label="Ngày đủ hàng" value={`${Math.round(result.enough * 100)}%`} />
            <Metric label="Dư mỗi ngày" value={formatKg(result.leftover)} />
            <Metric label="Thiếu mỗi ngày" value={formatKg(result.shortage)} />
          </dl>
        </div>

        <DemandChart mean={mean} sd={sd} qty={qty} />

        <p className="t-subhead mt-5 rounded-[var(--radius-md)] bg-fill px-4 py-3 text-label">
          {saving >= 50 ? (
            <>
              So với nhập đúng mức bán trung bình ({mean} kg), bạn bớt được khoảng{" "}
              <strong className="tabular text-label-accent">{formatMoney(saving)}</strong> tiền thất thoát mỗi ngày.
            </>
          ) : (
            <>Khi dư và thiếu thiệt hại như nhau, nhập đúng mức bán trung bình là hợp lý nhất.</>
          )}
        </p>
      </div>
    </div>
  );
}

function CostSlider({ id, label, value, onChange }: { id: string; label: string; value: number; onChange: (value: number) => void }) {
  return (
    <div>
      <div className="flex items-baseline justify-between gap-3">
        <label htmlFor={id} className="t-subhead font-semibold text-label">{label}</label>
        <span className="t-headline tabular text-label-accent">{formatMoney(value)}</span>
      </div>
      <input
        id={id}
        type="range"
        min={COST_MIN}
        max={COST_MAX}
        step={COST_STEP}
        value={value}
        aria-valuetext={formatMoney(value)}
        onChange={(event) => onChange(Number(event.target.value))}
        className="mt-1 h-11 w-full cursor-pointer accent-[var(--tint)]"
      />
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="t-footnote text-label-secondary">{label}</dt>
      <dd className="t-headline tabular text-label">{value}</dd>
    </div>
  );
}

const HEIGHT = 220;
const PAD = { top: 28, right: 12, bottom: 30, left: 12 };

/** Đường lượng bán có thể xảy ra trong ngày; phần trái vạch nhập là ngày đủ hàng, phần phải là ngày thiếu. */
function DemandChart({ mean, sd, qty }: { mean: number; sd: number; qty: number }) {
  const [ref, width] = useElementWidth<HTMLDivElement>();
  const [hover, setHover] = useState<number | null>(null);
  const clipId = useId();

  const lo = Math.max(0, mean - 3.2 * sd);
  const hi = mean + 3.2 * sd;
  const plotW = Math.max(0, width - PAD.left - PAD.right);
  const plotH = HEIGHT - PAD.top - PAD.bottom;
  const x = (kg: number) => PAD.left + ((kg - lo) / (hi - lo)) * plotW;
  const peak = pdf(0) / sd;
  const y = (density: number) => PAD.top + plotH - (density / peak) * plotH * 0.92;

  const { line, area } = (() => {
    const points: [number, number][] = [];
    for (let i = 0; i <= 120; i++) {
      const kg = lo + ((hi - lo) * i) / 120;
      points.push([x(kg), y(pdf((kg - mean) / sd) / sd)]);
    }
    const path = points.map(([px, py], i) => `${i ? "L" : "M"}${px.toFixed(1)},${py.toFixed(1)}`).join("");
    const base = PAD.top + plotH;
    return { line: path, area: `${path}L${x(hi).toFixed(1)},${base}L${x(lo).toFixed(1)},${base}Z` };
  })();

  const step = sd >= 12 ? 20 : 10;
  const ticks: number[] = [];
  for (let t = Math.ceil(lo / step) * step; t <= hi; t += step) ticks.push(t);

  const qx = x(qty);
  const hoverKg = hover === null ? null : Math.round(lo + ((hover - PAD.left) / plotW) * (hi - lo));
  const onMove = (event: PointerEvent<SVGRectElement>) => {
    const rect = event.currentTarget.getBoundingClientRect();
    setHover(Math.min(Math.max(event.clientX - rect.left + PAD.left, PAD.left), PAD.left + plotW));
  };

  return (
    <figure className="mt-6">
      <div className="t-footnote mb-2 flex flex-wrap gap-x-5 gap-y-1 text-label-secondary">
        <span className="inline-flex items-center gap-1.5">
          <span aria-hidden="true" className="size-2.5 rounded-sm bg-[var(--viz-sold)]" /> Ngày đủ hàng
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span aria-hidden="true" className="size-2.5 rounded-sm bg-[var(--viz-missed)]" /> Ngày thiếu hàng
        </span>
      </div>
      <div ref={ref} className="relative">
        {width > 0 && (
          <svg
            width={width}
            height={HEIGHT}
            role="img"
            aria-label={`Lượng bán trong ngày thường quanh ${mean} kg. Nhập ${qty} kg thì đủ hàng khoảng ${Math.round(cdf((qty - mean) / sd) * 100)}% số ngày.`}
            className="block select-none"
          >
            <defs>
              <clipPath id={`${clipId}-left`}>
                <rect x={0} y={0} width={Math.max(0, qx)} height={HEIGHT} />
              </clipPath>
              <clipPath id={`${clipId}-right`}>
                <rect x={qx} y={0} width={Math.max(0, width - qx)} height={HEIGHT} />
              </clipPath>
            </defs>

            <line x1={PAD.left} x2={PAD.left + plotW} y1={PAD.top + plotH} y2={PAD.top + plotH} className="stroke-separator" />
            <path d={area} clipPath={`url(#${clipId}-left)`} fill="var(--viz-sold)" fillOpacity={0.22} />
            <path d={area} clipPath={`url(#${clipId}-right)`} fill="var(--viz-missed)" fillOpacity={0.22} />
            <path d={line} fill="none" stroke="var(--label-tertiary)" strokeWidth={2} />

            {/* Vạch mức nhập */}
            <line x1={qx} x2={qx} y1={PAD.top - 6} y2={PAD.top + plotH} stroke="var(--label-accent)" strokeWidth={2} />
            <text
              x={qx}
              y={PAD.top - 12}
              textAnchor={qx < 60 ? "start" : qx > width - 60 ? "end" : "middle"}
              className="fill-label-accent text-[13px] font-semibold"
            >
              Nhập {qty} kg
            </text>

            {ticks.map((t) => (
              <text key={t} x={x(t)} y={HEIGHT - 8} textAnchor="middle" className="fill-label-secondary text-[12px] tabular-nums">
                {t} kg
              </text>
            ))}

            {hover !== null && hoverKg !== null && (
              <line x1={hover} x2={hover} y1={PAD.top} y2={PAD.top + plotH} stroke="var(--label-secondary)" strokeDasharray="3 3" />
            )}

            {/* Vùng nhận con trỏ rộng hơn đường vẽ */}
            <rect
              x={PAD.left}
              y={0}
              width={plotW}
              height={HEIGHT}
              fill="transparent"
              onPointerMove={onMove}
              onPointerDown={onMove}
              onPointerLeave={() => setHover(null)}
            />
          </svg>
        )}

        {hover !== null && hoverKg !== null && (
          <div
            aria-hidden="true"
            className="t-footnote pointer-events-none absolute top-8 z-10 w-max max-w-[220px] rounded-[var(--radius-sm)] border border-separator bg-surface-elevated px-3 py-2 shadow-[var(--shadow-float)]"
            style={{ left: Math.min(Math.max(hover - 110, 0), Math.max(0, width - 220)) }}
          >
            <p className="font-semibold text-label">Nếu nhập {hoverKg} kg</p>
            <p className="tabular text-label-secondary">Đủ hàng {Math.round(cdf((hoverKg - mean) / sd) * 100)}% số ngày</p>
          </div>
        )}
      </div>
      <figcaption className="t-footnote mt-2 text-label-secondary">
        Đường cong cho thấy lượng khách mua trong ngày thường rơi vào đâu. Rê chuột hoặc chạm vào biểu đồ để thử mức khác.
      </figcaption>
    </figure>
  );
}
