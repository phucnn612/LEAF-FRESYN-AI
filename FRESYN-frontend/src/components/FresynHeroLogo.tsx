import { useId } from "react";

interface FresynHeroLogoProps {
  className?: string;
  markOnly?: boolean;
}

/**
 * Logo FRESYN vector thuần túy (SVG 100%):
 * - Biểu tượng chiếc lá cách điệu (cánh trên xanh non, cánh dưới xanh thẫm)
 * - Chữ FRESYN dạng vector path toán học chuẩn xác, tuyệt đối không bị mờ hay vỡ nét trên màn hình Retina / 4K
 * - Gradient xanh lá đậm sang trọng với ánh sáng viền nhẹ
 * - Ambient drop-shadow vector tinh tế tạo chiều sâu thị giác, không làm nhòe cạnh chữ
 */
export default function FresynHeroLogo({
  className = "w-[270px] sm:w-[360px] md:w-[430px] lg:w-[470px] h-auto mx-auto select-none",
  markOnly = false,
}: FresynHeroLogoProps) {
  const id = useId().replaceAll(":", "");

  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox={markOnly ? "5 8 125 76" : "0 0 422 92"}
      className={className}
      aria-label={markOnly ? undefined : "FRESYN Logo"}
      aria-hidden={markOnly || undefined}
      role={markOnly ? undefined : "img"}
    >
      <defs>
        {/* Top Leaf Blade Gradient: Vibrant spring green to rich emerald */}
        <linearGradient id={`${id}-leaf-top`} x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#4ADE80" />
          <stop offset="30%" stopColor="#22C55E" />
          <stop offset="70%" stopColor="#16A34A" />
          <stop offset="100%" stopColor="#14532D" />
        </linearGradient>

        {/* Bottom Leaf Blade Gradient: Rich green to deep forest green */}
        <linearGradient id={`${id}-leaf-bottom`} x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#1E824C" />
          <stop offset="50%" stopColor="#14532D" />
          <stop offset="100%" stopColor="#0E3820" />
        </linearGradient>

        {/* Text Gradient: Deep forest green with subtle top highlight */}
        <linearGradient id={`${id}-text`} x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#19543E" />
          <stop offset="25%" stopColor="#134432" />
          <stop offset="100%" stopColor="#0B2B1E" />
        </linearGradient>

        {/* Ambient Depth Shadow: Vector-crisp without edge blurring */}
        <filter id={`${id}-depth`} x="-10%" y="-20%" width="125%" height="150%">
          <feDropShadow dx="0" dy="4" stdDeviation="5" floodColor="#0A2419" floodOpacity="0.20" />
          <feDropShadow dx="0" dy="1.5" stdDeviation="1.5" floodColor="#0A2419" floodOpacity="0.10" />
        </filter>
      </defs>

      <g filter={`url(#${id}-depth)`}>
        {/* 1. Cánh lá trên (Top Leaf Blade) */}
        <path
          d="M 18 52 C 18 28, 44 12, 80 12 C 100 12, 116 12, 124 13 C 114 21, 68 31, 20 52 Z"
          fill={`url(#${id}-leaf-top)`}
        />

        {/* 2. Cánh lá dưới & cuống lá (Bottom Leaf Blade & Stem) */}
        <path
          d="M 9 78 C 9 58, 18 43, 28 38 C 50 37, 78 37, 96 38 C 101 40, 102 47, 98 52 C 80 55, 54 55, 41 57 C 32 63, 28 71, 28 78 Z"
          fill={`url(#${id}-leaf-bottom)`}
        />

        {/* 3. Chữ FRESYN dạng vector path toán học chuẩn xác, tuyệt đối sắc nét trên Retina */}
        {!markOnly && <path
          d="M 161.33 36.99 L 160.25 42.90 L 175.94 42.90 L 173.57 56.43 L 157.94 56.43 L 154.85 74.00 L 138.50 74.00 L 147.50 23.02 L 180.34 23.02 L 177.89 36.99 Z M 205.20 74.00 L 198.21 55.35 L 196.20 55.35 L 193.03 74.00 L 176.97 74.00 L 185.97 23.02 L 206.92 23.02 Q 211.10 23.02 214.48 23.96 Q 217.87 24.90 220.24 26.70 Q 222.62 28.50 223.88 31.12 Q 225.14 33.75 225.14 37.14 Q 225.14 43.47 222.15 47.58 Q 219.16 51.68 213.98 53.19 L 223.92 74.00 Z M 201.52 44.77 Q 204.84 44.77 206.71 43.65 Q 208.58 42.54 208.58 40.09 Q 208.58 37.86 207.03 37.03 Q 205.48 36.20 202.82 36.20 L 199.72 36.20 L 198.21 44.77 Z M 225.16 74.00 L 234.16 23.02 L 267.50 23.02 L 265.05 36.92 L 247.41 36.92 L 246.54 41.82 L 263.39 41.82 L 261.09 54.78 L 244.24 54.78 L 243.30 60.10 L 263.03 60.10 L 260.58 74.00 Z M 298.84 38.22 Q 297.61 36.78 295.67 35.88 Q 293.72 34.98 291.13 34.98 Q 289.12 34.98 287.50 35.84 Q 285.88 36.70 285.88 38.50 Q 285.88 39.94 287.24 40.74 Q 288.61 41.53 291.28 42.39 Q 294.59 43.47 297.18 44.84 Q 299.77 46.21 301.57 48.01 Q 303.37 49.81 304.34 52.11 Q 305.32 54.42 305.32 57.30 Q 305.32 62.19 303.16 65.65 Q 301.00 69.10 297.65 71.26 Q 294.30 73.42 290.27 74.43 Q 286.24 75.44 282.42 75.44 Q 279.40 75.44 276.37 74.94 Q 273.35 74.43 270.58 73.50 Q 267.80 72.56 265.36 71.19 Q 262.91 69.82 261.11 68.10 L 272.48 57.58 Q 273.35 58.59 274.57 59.38 Q 275.80 60.18 277.13 60.72 Q 278.46 61.26 279.83 61.58 Q 281.20 61.90 282.35 61.90 Q 284.87 61.90 286.38 61.08 Q 287.89 60.25 287.89 58.66 Q 287.89 57.37 286.63 56.36 Q 285.37 55.35 281.92 54.27 Q 279.18 53.41 276.77 52.26 Q 274.36 51.10 272.59 49.48 Q 270.83 47.86 269.82 45.60 Q 268.81 43.33 268.81 40.09 Q 268.81 36.13 270.43 32.74 Q 272.05 29.36 275.04 26.88 Q 278.03 24.39 282.17 22.99 Q 286.31 21.58 291.28 21.58 Q 294.01 21.58 296.68 22.05 Q 299.34 22.52 301.72 23.35 Q 304.09 24.18 306.11 25.33 Q 308.12 26.48 309.49 27.92 Z M 337.23 53.05 L 333.56 74.00 L 316.93 74.00 L 320.60 53.05 L 307.14 23.02 L 325.71 23.02 L 331.18 38.79 L 342.06 23.02 L 362.36 23.02 Z M 382.83 74.00 L 372.75 48.73 L 372.46 48.73 L 368.50 74.00 L 352.30 74.00 L 361.30 23.02 L 377.64 23.02 L 387.94 49.59 L 388.23 49.59 L 392.40 23.02 L 408.60 23.02 L 399.60 74.00 Z "
          fill={`url(#${id}-text)`}
          fillRule="evenodd"
        />}
      </g>
    </svg>
  );
}
