import { useEffect } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { getActiveDataset } from "../api";

/** Cặp dataset/run đang phục vụ kết quả. Mọi truy vấn kết quả được khóa theo cặp này. */
export interface ResultScope {
  datasetId: number;
  runId: number;
}

export const ACTIVE_KEY = ["datasets", "active"] as const;
export const RESULTS_KEY = ["results"] as const;
/** Đơn nhập của cả cửa hàng. Lưu chi phí ở bất kỳ đâu phải làm mới khóa này. */
export const STORE_RECOMMENDATIONS_KEY = [...RESULTS_KEY, "store-recommendations"] as const;

export function scopeKey(scope: ResultScope, ...rest: (string | number | null)[]) {
  return [...RESULTS_KEY, scope.datasetId, scope.runId, ...rest];
}

export function useActiveDataset() {
  return useQuery({ queryKey: ACTIVE_KEY, queryFn: ({ signal }) => getActiveDataset({ signal }) });
}

/** Tải lại bộ dữ liệu đang hiển thị: dùng khi vừa có lượt mới được công bố. */
export function useReloadResults() {
  const queryClient = useQueryClient();
  return () => {
    void queryClient.invalidateQueries({ queryKey: ACTIVE_KEY });
    void queryClient.invalidateQueries({ queryKey: RESULTS_KEY });
  };
}

export function sameScope(a: ResultScope, b: { dataset_id: number; run_id: number }): boolean {
  return a.datasetId === b.dataset_id && a.runId === b.run_id;
}

/**
 * Hai phản hồi nhận cặp dataset/run khác nhau (vừa công bố giữa hai lần gọi): không ghép chúng
 * lên cùng một màn hình. Trả về true để trang hiện thông báo; hook tự tải lại cả bộ dữ liệu một lần.
 */
export function useScopeMismatch(mismatch: boolean): boolean {
  const reload = useReloadResults();
  useEffect(() => {
    if (mismatch) reload();
    // Chỉ chạy khi trạng thái lệch đổi (không phụ thuộc `reload`) để không lặp vô hạn nếu Backend lệch kéo dài.
  }, [mismatch]);
  return mismatch;
}
