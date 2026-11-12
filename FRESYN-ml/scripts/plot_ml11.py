"""Draw the ML-11 in-stock pinball comparison from the generated run record."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
NAME = "ml-11-164-chuoi"


def main() -> None:
    data = json.loads((REPORTS / "tables" / f"{NAME}.json").read_text(encoding="utf-8"))
    labels = {
        "moving_average_7": "7-day average",
        "lightgbm_sales": "LightGBM on sales",
        "fallback_baseline": "Fallback",
    }
    rows = [row for row in data["changes"] if row["amount"] == "pinball"]
    left, right = -0.12, 0.16

    def x(value):
        return 195 + 380 * (value - left) / (right - left)

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="720" height="280" viewBox="0 0 720 280" role="img">',
        '<title>Model B pinball loss relative to each reference on in-stock days</title>',
        '<rect width="720" height="280" fill="white"/>',
        '<g fill="#182236" font-family="Arial, sans-serif" font-size="14">',
        '<text x="20" y="28" font-size="19" font-weight="bold">Model B pinball loss on in-stock days</text>',
        '<text x="20" y="51">Relative change and 95% bootstrap intervals over products</text>',
        f'<line x1="{x(0)}" x2="{x(0)}" y1="68" y2="204" stroke="#687385" stroke-dasharray="4 4"/>',
    ]
    for index, row in enumerate(rows):
        y = 90 + 46 * index
        parts.extend([
            f'<text x="20" y="{y + 5}">{labels[row["reference"]]}</text>',
            f'<line x1="{x(row["ci_low"])}" x2="{x(row["ci_high"])}" y1="{y}" y2="{y}" stroke="#17527e" stroke-width="3"/>',
            f'<circle cx="{x(row["change"])}" cy="{y}" r="5" fill="#17527e"/>',
            f'<text x="600" y="{y + 5}">{row["change"]:+.1%}</text>',
        ])
    for tick in (-0.10, -0.05, 0, 0.05, 0.10, 0.15):
        parts.append(f'<text x="{x(tick)}" y="225" text-anchor="middle">{tick:.0%}</text>')
    parts.extend([
        '<text x="20" y="260">Source: Dingdong-Inc, FreshRetailNet-50K (CC BY 4.0).</text>',
        '</g></svg>',
    ])
    (REPORTS / f"{NAME}.svg").write_text("\n".join(parts) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
