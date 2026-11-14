import { request } from "./client";
import type {
  CostInput,
  DatasetAccepted,
  DatasetStatus,
  ProductCosts,
  ProductDemand,
  ProductList,
  ProductRecommendation,
  ProductStockouts,
  RunAccepted,
  RunStatus,
  StoreRecommendations,
} from "./types";

// Trang không gọi fetch trực tiếp: mọi truy cập Backend đi qua các hàm này.
type Opts = { signal?: AbortSignal };

export const getActiveDataset = ({ signal }: Opts = {}) =>
  request<DatasetStatus>("/datasets/active", { signal });

export const uploadDataset = (file: File, { signal }: Opts = {}) => {
  const form = new FormData();
  form.append("file", file);
  return request<DatasetAccepted>("/datasets", { method: "POST", form, signal });
};

export const getRun = (datasetId: number, runId: number, { signal }: Opts = {}) =>
  request<RunStatus>(`/datasets/${datasetId}/runs/${runId}`, { signal });

export const retryRun = (datasetId: number) =>
  request<RunAccepted>(`/datasets/${datasetId}/runs`, { method: "POST" });

export const getProducts = ({ signal }: Opts = {}) =>
  request<ProductList>("/products", { signal });

export const getDemand = (productId: number, { signal }: Opts = {}) =>
  request<ProductDemand>(`/products/${productId}/demand`, { signal });

export const getStockouts = (productId: number, { signal }: Opts = {}) =>
  request<ProductStockouts>(`/products/${productId}/stockouts`, { signal });

export const getCosts = (productId: number, { signal }: Opts = {}) =>
  request<ProductCosts>(`/products/${productId}/costs`, { signal });

export const putCosts = (productId: number, costs: CostInput) =>
  request<ProductCosts>(`/products/${productId}/costs`, { method: "PUT", json: costs });

/** Không truyền `costs`: dùng chi phí đã lưu. Truyền `costs`: xem thử, không lưu. */
export const getRecommendation = (
  productId: number,
  costs?: CostInput,
  { signal }: Opts = {},
) =>
  request<ProductRecommendation>(`/products/${productId}/recommendation`, {
    query: costs ? { c_d: costs.c_d, c_t: costs.c_t } : undefined,
    signal,
  });

/** Đơn nhập: gợi ý theo chi phí đã lưu của mọi mặt hàng, một lần gọi. */
export const getStoreRecommendations = ({ signal }: Opts = {}) =>
  request<StoreRecommendations>("/recommendations", { signal });
