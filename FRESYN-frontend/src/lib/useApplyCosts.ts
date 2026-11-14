import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { putCosts, type CostInput } from "../api";
import { RESULTS_KEY } from "./scope";

/** Lưu dở dang: đã lưu `saved` trên `total` mặt hàng thì mặt hàng `failedProductId` lỗi. */
export class PartialSaveError extends Error {
  constructor(
    readonly saved: number,
    readonly total: number,
    readonly failedProductId: number,
    readonly reason: unknown,
  ) {
    super("partial save");
  }
}

/**
 * Đặt một cặp chi phí cho nhiều mặt hàng bằng `PUT .../costs` có sẵn, lần lượt từng mặt hàng. Dừng ở lỗi đầu tiên
 * (các mặt hàng đã lưu vẫn được giữ) và luôn làm mới đơn nhập, chi phí từng mặt hàng và gợi ý sau khi xong.
 */
export function useApplyCosts() {
  const queryClient = useQueryClient();
  const [progress, setProgress] = useState<{ done: number; total: number } | null>(null);

  const mutation = useMutation({
    mutationFn: async ({ productIds, costs }: { productIds: number[]; costs: CostInput }) => {
      const total = productIds.length;
      setProgress({ done: 0, total });
      for (const [index, productId] of productIds.entries()) {
        try {
          await putCosts(productId, costs);
        } catch (error) {
          throw new PartialSaveError(index, total, productId, error);
        }
        setProgress({ done: index + 1, total });
      }
      return total;
    },
    onSettled: async () => {
      setProgress(null);
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["products"] }),
        queryClient.invalidateQueries({ queryKey: RESULTS_KEY }),
      ]);
    },
  });

  return { mutation, progress };
}
