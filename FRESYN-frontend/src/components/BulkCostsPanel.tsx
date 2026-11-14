import { useId, useMemo, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { getStoreRecommendations, type StoreRecommendationItem } from "../api";
import { parseCostPair, pickCostTargets } from "../lib/costs";
import { STORE_RECOMMENDATIONS_KEY } from "../lib/scope";
import { formatNumber, formatUnit, isNormalizedUnit } from "../lib/format";
import { PartialSaveError, useApplyCosts } from "../lib/useApplyCosts";
import { errorMessage } from "./StateBlocks";
import CostField from "./CostField";
import Icon from "./Icon";
import Notice from "./Notice";

/**
 * Đặt một cặp chi phí cho nhiều mặt hàng cùng đơn vị. Chỉ gọi `PUT .../costs` có sẵn cho từng mặt hàng,
 * nên không đổi Backend. Mặc định chỉ mặt hàng chưa có chi phí; ghi đè chi phí đã đặt phải tự chọn và được nói rõ.
 */
export default function BulkCostsPanel({ items }: { items: StoreRecommendationItem[] }) {
  const unitId = useId();
  const overwriteId = useId();
  const [form, setForm] = useState({ du: "", thieu: "" });
  const [chosenUnit, setChosenUnit] = useState<string | null>(null);
  const [overwrite, setOverwrite] = useState(false);
  const [userOpen, setUserOpen] = useState<boolean | null>(null);
  const [checking, setChecking] = useState(false);
  const queryClient = useQueryClient();
  const { mutation, progress } = useApplyCosts();

  const withForecast = useMemo(() => items.filter((item) => item.result_status !== "unavailable"), [items]);
  const units = useMemo(() => [...new Set(withForecast.map((item) => item.unit))], [withForecast]);
  const missing = withForecast.filter((item) => item.costs === null);

  // Đơn vị mặc định là đơn vị còn nhiều mặt hàng chưa có chi phí nhất.
  const defaultUnit = useMemo(() => {
    const counts = new Map<string, number>();
    for (const item of missing) counts.set(item.unit, (counts.get(item.unit) ?? 0) + 1);
    return [...counts.entries()].sort((a, b) => b[1] - a[1])[0]?.[0] ?? units[0] ?? "";
  }, [missing, units]);
  const unit = chosenUnit !== null && units.includes(chosenUnit) ? chosenUnit : defaultUnit;

  const fresh = pickCostTargets(items, unit, false);
  const targets = pickCostTargets(items, unit, overwrite);
  const existing = targets.length - fresh.length;
  const pair = parseCostPair(form.du, form.thieu);
  const needsCosts = missing.length > 0;
  const suffix = isNormalizedUnit(unit) ? "/ đơn vị" : `đ / ${unit}`;
  const nameOf = (productId: number) => {
    const item = items.find((candidate) => candidate.product_id === productId);
    return item ? (item.name ?? item.product_code) : `#${productId}`;
  };

  if (units.length === 0) return null;

  const submit = async () => {
    if (!pair || targets.length === 0 || checking) return;
    // Danh sách trên màn hình có thể đã cũ (chi phí vừa được đặt ở nơi khác, hoặc có lượt mới): đọc lại ngay trước khi
    // lưu để không ghi đè chi phí mà người dùng không chọn ghi đè. Backend lưu theo kiểu upsert nên đây chỉ thu hẹp
    // khoảng hở, không loại bỏ hẳn; MVP một người dùng nên chấp nhận.
    setChecking(true);
    let latest = items;
    try {
      latest = (
        await queryClient.fetchQuery({
          queryKey: STORE_RECOMMENDATIONS_KEY,
          queryFn: ({ signal }) => getStoreRecommendations({ signal }),
          staleTime: 0,
        })
      ).items;
    } catch {
      // Không đọc lại được thì dùng danh sách đang hiện; lỗi thật sẽ lộ ra ở lần lưu.
    } finally {
      setChecking(false);
    }
    const productIds = pickCostTargets(latest, unit, overwrite).map((item) => item.product_id);
    if (productIds.length === 0) return;
    mutation.mutate({ productIds, costs: pair }, { onSuccess: () => setOverwrite(false) });
  };

  return (
    <section className="no-print space-y-3" aria-labelledby={`${unitId}-title`}>
      <details className="card group" open={userOpen ?? needsCosts}>
        <summary
          className="flex min-h-[var(--hit)] cursor-pointer items-center gap-2"
          onClick={(event) => {
            event.preventDefault();
            setUserOpen(!(userOpen ?? needsCosts));
          }}
        >
          <Icon name="chevron" size={14} className="text-tint transition-transform group-open:rotate-90" />
          <span>
            <span id={`${unitId}-title`} className="t-headline">Đặt chi phí chung</span>
            <span className="t-footnote block text-label-secondary">
              {needsCosts
                ? `Một cặp chi phí cho ${formatNumber(missing.length)} mặt hàng chưa có chi phí.`
                : "Đổi chi phí của nhiều mặt hàng cùng lúc."}
            </span>
          </span>
        </summary>

        <form
          className="mt-4 space-y-4"
          onSubmit={(event) => {
            event.preventDefault();
            submit();
          }}
        >
          {units.length > 1 && (
            <div>
              <label htmlFor={unitId} className="t-subhead t-strong block">Đơn vị bán</label>
              <p className="t-footnote mt-0.5 text-label-secondary">
                Chi phí tính theo từng đơn vị nên mỗi lần chỉ áp cho mặt hàng cùng đơn vị.
              </p>
              <select
                id={unitId}
                className="field mt-2 w-auto pr-8"
                value={unit}
                disabled={mutation.isPending}
                onChange={(event) => setChosenUnit(event.target.value)}
              >
                {units.map((value) => (
                  <option key={value} value={value}>{formatUnit(value)}</option>
                ))}
              </select>
            </div>
          )}

          <div className="grid gap-4 sm:grid-cols-2">
            <CostField
              label={`Chi phí khi dư một ${formatUnit(unit)}`}
              hint="Thường là giá vốn trừ giá trị thu hồi được."
              suffix={suffix}
              value={form.du}
              disabled={mutation.isPending}
              onChange={(du) => setForm((current) => ({ ...current, du }))}
            />
            <CostField
              label={`Chi phí khi thiếu một ${formatUnit(unit)}`}
              hint="Thường là giá bán trừ giá vốn."
              suffix={suffix}
              value={form.thieu}
              disabled={mutation.isPending}
              onChange={(thieu) => setForm((current) => ({ ...current, thieu }))}
            />
          </div>

          {withForecast.some((item) => item.unit === unit && item.costs !== null) && (
            <label htmlFor={overwriteId} className="flex min-h-[var(--hit)] cursor-pointer items-center gap-3 t-subhead">
              <input
                id={overwriteId}
                type="checkbox"
                className="size-4 accent-[var(--tint)]"
                checked={overwrite}
                disabled={mutation.isPending}
                onChange={(event) => setOverwrite(event.target.checked)}
              />
              Ghi đè cả mặt hàng đã có chi phí
            </label>
          )}
          {overwrite && existing > 0 && (
            <Notice tone="warning" title={`Chi phí cũ của ${formatNumber(existing)} mặt hàng sẽ bị thay`}>
              Cặp chi phí bạn nhập sẽ thay chi phí đã lưu của các mặt hàng tính theo {formatUnit(unit)}. Việc này không hoàn tác được.
            </Notice>
          )}

          <div className="flex flex-wrap items-center gap-3">
            <button type="submit" className="btn btn-filled" disabled={!pair || targets.length === 0 || mutation.isPending || checking}>
              {mutation.isPending || checking
                ? "Đang lưu…"
                : targets.length === 0
                  ? "Không có mặt hàng nào để áp"
                  : `Lưu chi phí cho ${formatNumber(targets.length)} mặt hàng`}
            </button>
            {targets.length === 0 && !mutation.isPending && (
              <span className="t-footnote text-label-secondary">
                Mọi mặt hàng tính theo {formatUnit(unit)} đã có chi phí. Chọn ghi đè nếu muốn đổi.
              </span>
            )}
          </div>
        </form>
      </details>

      <div role="status" aria-live="polite" className="empty:hidden">
        {progress && (
          <Notice tone="info" title={`Đang lưu chi phí ${formatNumber(progress.done)}/${formatNumber(progress.total)}…`}>
            Giữ nguyên trang này cho tới khi xong.
          </Notice>
        )}
        {mutation.isSuccess && !mutation.isPending && (
          <Notice tone="success" title={`Đã lưu chi phí cho ${formatNumber(mutation.data)} mặt hàng`}>
            Bảng bên dưới đã cập nhật mức nên có theo chi phí mới.
          </Notice>
        )}
        {mutation.isError && (
          <Notice tone="error" title="Chưa lưu xong chi phí">
            {mutation.error instanceof PartialSaveError ? (
              <>
                Đã lưu {formatNumber(mutation.error.saved)}/{formatNumber(mutation.error.total)} mặt hàng, dừng ở{" "}
                <strong>{nameOf(mutation.error.failedProductId)}</strong>: {errorMessage(mutation.error.reason)} Bấm lưu lại để
                làm tiếp; mặt hàng đã lưu được bỏ qua khi không chọn ghi đè.
              </>
            ) : (
              errorMessage(mutation.error)
            )}
          </Notice>
        )}
      </div>
    </section>
  );
}
