// Kiểu dữ liệu lấy từ openapi.json của Backend (chạy `npm run gen:api` để sinh lại schema.d.ts).
import type { components } from "./schema";

type S = components["schemas"];

export type DatasetAccepted = S["DatasetAccepted"];
export type DatasetStatus = S["DatasetStatus"];
export type DatasetSummary = S["DatasetSummary"];
export type RunAccepted = S["RunAccepted"];
export type RunStatus = S["RunStatus"];
export type ProductList = S["ProductList"];
export type ProductSummary = S["ProductSummary"];
export type ProductDemand = S["ProductDemand"];
export type DemandDay = S["DemandDay"];
export type ProductStockouts = S["ProductStockouts"];
export type HourStockouts = S["HourStockouts"];
export type WeekdayStockouts = S["WeekdayStockouts"];
export type ProductCosts = S["ProductCosts"];
export type Costs = S["Costs"];
export type CostInput = S["CostInput"];
export type ProductRecommendation = S["ProductRecommendation"];
export type Quantile = S["Quantile"];
export type StoreRecommendations = S["StoreRecommendations"];
export type StoreRecommendationItem = S["StoreRecommendationItem"];
export type ResultStatus = ProductSummary["result_status"];

export interface ApiErrorBody {
  code: string;
  message: string;
  details?: unknown;
  total_errors?: number | null;
  total_conflicts?: number | null;
}
