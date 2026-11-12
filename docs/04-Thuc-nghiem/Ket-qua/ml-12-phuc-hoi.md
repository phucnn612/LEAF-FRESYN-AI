# ML-12 recovery comparison

Run from FRESYN-ml with `python scripts/compare_recovery.py`.

ML-05 simulation with seed 0, 254 cuts from 2549 eligible in-stock days and 42.1% of total sales hidden. The sample has 50 series.
Hourly profile thresholds are 0.2 available share and 7 profile days. The other methods fit before each Monday. Only in-stock historical hours supply training labels.

## Accuracy on 206 common product-days

| Method | Coverage across all cuts | MAE | WAPE | Bias | Recovery seconds |
|---|---:|---:|---:|---:|---:|
| Observed sales | 254/254 | 0.3563 | 0.3301 | -0.3301 | — |
| Hourly profile | 208/254 | 0.2317 | 0.2147 | -0.0307 | 0.14 |
| Hourly LightGBM | 246/254 | 0.2122 | 0.1966 | +0.0045 | 2.31 |
| DLinear (adapted) | 246/254 | 0.2486 | 0.2304 | +0.0244 | 0.20 |

Data source: [Dingdong-Inc, FreshRetailNet-50K](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K), CC BY 4.0.

## Relative change in absolute error vs hourly profile

| Method | Change | 95% interval (bootstrap by product) |
|---|---:|---:|
| Hourly LightGBM | -8.4% | -19.8% to +5.2% |
| DLinear (adapted) | +7.3% | -2.6% to +18.9% |

Data source: [Dingdong-Inc, FreshRetailNet-50K](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K), CC BY 4.0.

## Accuracy across all cuts with observed sales as fallback

| Method | MAE | WAPE | Bias |
|---|---:|---:|---:|
| Hourly profile | 0.3608 | 0.3246 | -0.1797 |
| Hourly LightGBM | 0.2468 | 0.2221 | -0.0145 |
| DLinear (adapted) | 0.3061 | 0.2754 | +0.0024 |

Data source: [Dingdong-Inc, FreshRetailNet-50K](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K), CC BY 4.0.

## Scope and provenance

- DLinear is a NumPy adaptation of a recovery comparator listed by [Dingdong-Inc](https://github.com/Dingdong-Inc/frn-50k-baseline/blob/main/README.md#latent-demand-recovery). It uses one day at a time, a five-hour moving average, availability masks and ridge fits on artificially hidden hours. The published implementation uses longer windows and PyPOTS neural training. The [upstream repository license](https://github.com/Dingdong-Inc/frn-50k-baseline/blob/main/LICENSE) is Apache 2.0. No upstream source is bundled.
- The comparison uses randomly cut in-stock days from one store. Real stockouts may have different demand. The ML-05 cut also hides sales outside the selling window after each cut, while all three methods only impute within selling hours.
- Dataset revision `08c1fab7f9257bc73679d415d65d644165d351d4`. Train sample SHA-256 `ae3e40b539b0f087b6b465190a9b99e0eb7b2e6aae9a28ffa3428093395862b0`, eval sample SHA-256 `f06db21cae92440297a7dbb4f4e65f2eb7f34bd4a2420bf584ea4ed14a132111`.
- Run at HEAD `4ec0b0b`. Uncommitted source, script or config changes: True. NumPy 2.5.4, pandas 3.1.1, LightGBM 4.6.0.
