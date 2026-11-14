import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  getCosts,
  getRecommendation,
  getStoreRecommendations,
  putCosts,
  type CostInput,
  type ProductRecommendation,
} from "../api";
import CostField from "../components/CostField";
import Notice from "../components/Notice";
import QuantileStrip from "../components/QuantileStrip";
import { EmptyState, ErrorState, LoadingBlock, errorMessage } from "../components/StateBlocks";
import WarningList from "../components/WarningList";
import { parseCostPair, pickCostTargets, sameCosts } from "../lib/costs";
import { formatCost, formatDate, formatNumber, formatQuantity, formatShare, formatRatio, formatUnit, isNormalizedUnit } from "../lib/format";
import { methodLabel } from "../lib/labels";
import { STORE_RECOMMENDATIONS_KEY, sameScope, scopeKey, useScopeMismatch } from "../lib/scope";
import { PartialSaveError, useApplyCosts } from "../lib/useApplyCosts";
import { useProductContext } from "./ProductLayout";

const PREVIEW_DEBOUNCE_MS = 400;

export default function RecommendationPage() {
  const { product, scope } = useProductContext();
  const productId = product.product_id;
  const queryClient = useQueryClient();

  // Chi phí ĐÃ LƯU là dữ liệu máy chủ; chi phí ĐANG GÕ là trạng thái giao diện.
  const costsKey = ["products", productId, "costs"];
  const costs = useQuery({
    queryKey: costsKey,
    queryFn: ({ signal }) => getCosts(productId, { signal }),
  });
  const saved = costs.data?.costs ?? null;

  // `draft` là null cho tới khi người dùng gõ: lúc đó hai ô hiện chi phí đã lưu (nếu có).
  const [draft, setDraft] = useState<{ du: string; thieu: string } | null>(null);
  const inputs = draft ?? { du: saved ? String(saved.c_d) : "", thieu: saved ? String(saved.c_t) : "" };
  const typed = parseCostPair(inputs.du, inputs.thieu);

  // Xem thử: chỉ sau khi ngừng gõ một nhịp và cả hai ô hợp lệ. Ô sai thì không gọi API, giữ kết quả cũ.
  const [preview, setPreview] = useState<CostInput | null>(null);
  const typedDu = typed?.c_d;
  const typedThieu = typed?.c_t;
  useEffect(() => {
    if (draft === null || typedDu === undefined || typedThieu === undefined) return;
    const timer = setTimeout(() => setPreview({ c_d: typedDu, c_t: typedThieu }), PREVIEW_DEBOUNCE_MS);
    return () => clearTimeout(timer);
  }, [draft, typedDu, typedThieu]);

  // Không truyền chi phí: Backend dùng chi phí đã lưu. Khóa truy vấn gồm dataset, run, mặt hàng và cặp
  // chi phí, nên mỗi cặp có kết quả riêng và phản hồi về muộn của cặp cũ không thể đè lên cặp mới.
  const previewCosts = preview && !sameCosts(preview, saved) ? preview : undefined;
  const savedKey = scopeKey(scope, "recommendation", productId, null, null);
  const recommendation = useQuery({
    queryKey: scopeKey(scope, "recommendation", productId, previewCosts?.c_d ?? null, previewCosts?.c_t ?? null),
    queryFn: ({ signal }) => getRecommendation(productId, previewCosts, { signal }),
    // Trong cùng một lượt, kết quả xem thử của một cặp chi phí không đổi: quay lại cặp cũ thì dùng ngay
    // bộ nhớ đệm. Kết quả theo chi phí đã lưu vẫn được đọc lại vì chi phí có thể vừa được lưu ở nơi khác.
    staleTime: previewCosts ? Infinity : 0,
  });

  // Kết quả hợp lệ gần nhất: giữ trên màn hình (làm mờ) trong lúc chờ hoặc khi lần gọi mới lỗi.
  // Trang được dựng lại khi đổi mặt hàng hoặc đổi lượt, nên giá trị này không lẫn sang nơi khác.
  const lastGood = useRef<ProductRecommendation | null>(null);
  // Chỉ giữ kết quả cùng dataset/run với danh sách đang hiển thị: kết quả lệch lượt không bao giờ được dùng lại.
  if (recommendation.data && sameScope(scope, recommendation.data)) lastGood.current = recommendation.data;

  // Mặt hàng khác cùng đơn vị mà chưa có chi phí: mời áp cặp chi phí vừa lưu cho chúng (dùng chung bộ nhớ đệm với Đơn nhập).
  const storeOrder = useQuery({
    queryKey: STORE_RECOMMENDATIONS_KEY,
    queryFn: ({ signal }) => getStoreRecommendations({ signal }),
  });
  const applyCosts = useApplyCosts();

  const save = useMutation({
    mutationFn: (pair: CostInput) => putCosts(productId, pair),
    onSuccess: async (result) => {
      queryClient.setQueryData(costsKey, result);
      setDraft(null);
      setPreview(null);
      // Gợi ý theo chi phí đã lưu trong bộ nhớ đệm là của cặp cũ: bỏ đi và đọc lại, không hiện như kết quả mới.
      await Promise.all([
        queryClient.resetQueries({ queryKey: savedKey, exact: true }),
        queryClient.invalidateQueries({ queryKey: costsKey }),
        queryClient.invalidateQueries({ queryKey: STORE_RECOMMENDATIONS_KEY }),
      ]);
    },
  });

  const editCost = (next: { du: string; thieu: string }) => {
    if (save.isError || save.isSuccess) save.reset();
    setDraft(next);
  };

  // Phản hồi thuộc lượt khác với danh sách đang hiển thị: không ghép, tải lại cả bộ dữ liệu.
  const mismatch = useScopeMismatch(!!recommendation.data && !sameScope(scope, recommendation.data));
  if (mismatch)
    return <Notice tone="info" title="Kết quả vừa được cập nhật" live>Đang tải lại theo lượt xử lý mới nhất…</Notice>;

  const data = recommendation.data ?? lastGood.current;
  if (costs.isError && !costs.data) return <ErrorState error={costs.error} onRetry={() => void costs.refetch()} />;
  if (!data) {
    return recommendation.isError ? (
      <ErrorState error={recommendation.error} onRetry={() => void recommendation.refetch()} />
    ) : (
      <LoadingBlock label="Đang đọc gợi ý nhập" lines={4} />
    );
  }
  if (costs.isPending) return <LoadingBlock label="Đang đọc gợi ý nhập" lines={4} />;
  const unit = data.unit;

  if (data.result_status === "unavailable") {
    return (
      <div className="space-y-4">
        <EmptyState
          icon="info"
          title="Chưa có gợi ý cho mặt hàng này"
          description="Hệ thống chưa đủ dữ liệu để dự báo. Bổ sung lịch sử bán của mặt hàng rồi tải lại tệp."
        />
        <WarningList warnings={data.warnings} />
      </div>
    );
  }

  // Trạng thái hiển thị suy từ YÊU CẦU đã gửi, không so số trong phản hồi (Backend có thể làm tròn chi phí).
  const requested = previewCosts ?? null;
  const wanted = draft !== null && typed ? (sameCosts(typed, saved) ? null : typed) : requested;
  const debouncing = wanted === null ? requested !== null : !sameCosts(wanted, requested);
  const failed = recommendation.isError && !debouncing;
  const updating = !failed && (debouncing || recommendation.data === undefined || recommendation.isFetching);
  // Ô đang sai: không gọi API, nên số đang hiện là của cặp hợp lệ trước đó, không phải của số đang gõ.
  const formInvalid = draft !== null && typed === null;
  const isPreview = requested !== null && !updating && !failed && !formInvalid;
  const dimmed = updating || failed || formInvalid;
  const canSave = typed !== null && !sameCosts(typed, saved) && !save.isPending;
  const costSuffix = isNormalizedUnit(unit) ? "/ đơn vị" : `đ / ${unit}`;
  const others = saved
    ? pickCostTargets(storeOrder.data?.items ?? [], unit, false).filter((item) => item.product_id !== productId)
    : [];

  return (
    <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_22rem] lg:items-start">
      <section aria-labelledby="rec-title" className="card">
        <h2 id="rec-title" className="t-subhead text-label-secondary">
          Mức hàng nên có cho ngày <span className="tabular">{formatDate(data.target_date)}</span>
        </h2>

        {data.recommended_qty === null ? (
          <p className="t-title-3 mt-3 max-w-prose">
            Nhập chi phí dư và chi phí thiếu để xem mức hàng nên có.
          </p>
        ) : (
          <div className={dimmed ? "stale" : "fresh"} aria-busy={updating}>
            <p className="mt-2 flex flex-wrap items-baseline gap-x-2">
              <span className="text-[2.75rem] leading-[1.12] font-bold text-label-accent tabular">
                {formatNumber(data.recommended_qty)}
              </span>
              <span className="t-title-3 font-medium text-label-secondary">{formatUnit(unit)}</span>
            </p>
            <Explanation data={data} />
          </div>
        )}

        <p className="t-footnote mt-3 min-h-[1lh] text-label-secondary" role="status">
          {updating
            ? "Đang cập nhật…"
            : formInvalid && data.recommended_qty !== null
              ? "Số này ứng với chi phí hợp lệ gần nhất. Sửa ô đang báo lỗi để cập nhật."
              : isPreview
                ? "Đang xem thử với chi phí chưa lưu."
                : ""}
        </p>
        {failed && (
          <div className="mb-3">
            <Notice tone="error" title="Chưa cập nhật được gợi ý" live>
              <p>
                {errorMessage(recommendation.error)}
                {data.recommended_qty !== null && " Số đang hiện là kết quả gần nhất, không ứng với chi phí vừa nhập."}
              </p>
              {/* Ô đang sai thì không gọi lại API với cặp cũ: sửa ô sẽ tự gửi yêu cầu mới. */}
              {!formInvalid && (
                <button type="button" className="btn btn-gray btn-sm mt-3" onClick={() => void recommendation.refetch()}>
                  Thử lại
                </button>
              )}
            </Notice>
          </div>
        )}

        {data.recommended_qty !== null && <Assumptions data={data} />}
      </section>

      <form
        aria-labelledby="cost-title"
        className="card space-y-5 lg:col-start-2 lg:row-span-3 lg:row-start-1"
        onSubmit={(event) => {
          event.preventDefault();
          if (typed && canSave) save.mutate(typed);
        }}
      >
        <div>
          <h2 id="cost-title" className="t-headline">Chi phí của bạn</h2>
          <p className="t-footnote mt-1 text-label-secondary">
            Mức hàng phụ thuộc vào tỷ lệ giữa hai chi phí. Đổi số để xem thử; kết quả chỉ được giữ khi bạn lưu.
          </p>
        </div>
        <CostField
          label={`Chi phí khi dư một ${formatUnit(unit)}`}
          hint="Thường là giá vốn trừ giá trị thu hồi được."
          suffix={costSuffix}
          value={inputs.du}
          disabled={save.isPending}
          onChange={(du) => editCost({ ...inputs, du })}
        />
        <CostField
          label={`Chi phí khi thiếu một ${formatUnit(unit)}`}
          hint="Thường là giá bán trừ giá vốn."
          suffix={costSuffix}
          value={inputs.thieu}
          disabled={save.isPending}
          onChange={(thieu) => editCost({ ...inputs, thieu })}
        />
        {isNormalizedUnit(unit) && (
          <p className="t-footnote text-label-secondary">
            Dữ liệu này dùng đơn vị chuẩn hóa, nên chi phí là số của kịch bản, không phải tiền thật.
          </p>
        )}
        <div>
          <button type="submit" className="btn btn-filled w-full" disabled={!canSave}>
            {save.isPending ? "Đang lưu…" : "Lưu chi phí"}
          </button>
          <p className="t-footnote mt-2 text-label-secondary" role="status">
            {save.isSuccess && draft === null
              ? "Đã lưu chi phí."
              : saved
                ? `Chi phí đã lưu: dư ${formatCost(saved.c_d, unit)}, thiếu ${formatCost(saved.c_t, unit)}.`
                : "Chưa lưu chi phí cho mặt hàng này."}
          </p>
          {save.isError && (
            <p className="field-error" role="alert">
              Chưa lưu được: {errorMessage(save.error)}
            </p>
          )}
        </div>

        {/* Chỉ khi hai ô đang hiện đúng là cặp đã lưu: lời mời áp cặp đã lưu, không phải số đang gõ. */}
        {saved && draft === null && (others.length > 0 || applyCosts.mutation.isSuccess || applyCosts.mutation.isError) && (
          <div className="border-t-[0.5px] border-separator pt-4" role="status" aria-live="polite">
            {others.length > 0 && !applyCosts.mutation.isPending && (
              <>
                <p className="t-subhead">
                  Còn <strong>{formatNumber(others.length)}</strong> mặt hàng tính theo {formatUnit(unit)} chưa có chi phí.
                </p>
                <button
                  type="button"
                  className="btn btn-tinted btn-sm mt-2"
                  onClick={() => applyCosts.mutation.mutate({ productIds: others.map((item) => item.product_id), costs: saved })}
                >
                  Dùng cặp chi phí này cho {formatNumber(others.length)} mặt hàng
                </button>
              </>
            )}
            {applyCosts.mutation.isPending && applyCosts.progress && (
              <p className="t-subhead">
                Đang lưu chi phí {formatNumber(applyCosts.progress.done)}/{formatNumber(applyCosts.progress.total)}…
              </p>
            )}
            {applyCosts.mutation.isSuccess && others.length === 0 && (
              <p className="t-subhead">Đã đặt cặp chi phí này cho các mặt hàng còn lại. <Link to="/don-nhap" className="text-tint hover:underline">Xem đơn nhập</Link></p>
            )}
            {applyCosts.mutation.isError && (
              <p className="field-error">
                {applyCosts.mutation.error instanceof PartialSaveError
                  ? `Mới lưu ${formatNumber(applyCosts.mutation.error.saved)}/${formatNumber(applyCosts.mutation.error.total)} mặt hàng: ${errorMessage(applyCosts.mutation.error.reason)}`
                  : errorMessage(applyCosts.mutation.error)}
              </p>
            )}
          </div>
        )}
      </form>

      <WarningList warnings={data.warnings} />

      <section aria-labelledby="forecast-title" className="card">
        <h2 id="forecast-title" className="t-headline">
          Dự báo nhu cầu ngày <span className="tabular">{formatDate(data.target_date)}</span>
        </h2>
        <p className="t-footnote mt-1 mb-4 text-label-secondary">
          Đây là ước lượng, không phải số đo. Mỗi chấm là một mức mà nhu cầu được dự báo không vượt quá với khả
          năng tương ứng.
          {methodLabel(data.method) && <> Cách tính: {methodLabel(data.method)}.</>}
        </p>
        {data.quantiles.length === 0 ? (
          <Notice tone="info">Chưa có dãy dự báo cho mặt hàng này.</Notice>
        ) : (
          <QuantileStrip quantiles={data.quantiles} recommendedQty={data.recommended_qty} unit={unit} />
        )}
      </section>
    </div>
  );
}

/** Lời giải thích ghép từ các trường API trả về, theo mẫu câu cố định. */
function Explanation({ data }: { data: ProductRecommendation }) {
  if (!data.costs || data.alpha === null || data.recommended_qty === null) return null;
  const { c_d, c_t } = data.costs;
  const du = formatCost(c_d, data.unit);
  const thieu = formatCost(c_t, data.unit);
  const compare =
    c_t > c_d
      ? `Chi phí thiếu (${thieu}) gấp ${formatRatio(c_t / c_d)} lần chi phí dư (${du})`
      : c_t < c_d
        ? `Chi phí dư (${du}) gấp ${formatRatio(c_d / c_t)} lần chi phí thiếu (${thieu})`
        : `Chi phí thiếu và chi phí dư bằng nhau (${du})`;
  const median = data.quantiles.find((q) => q.level === 0.5);

  return (
    <p className="t-prose tabular mt-3 max-w-prose">
      {compare}, nên hệ thống chọn mức mà nhu cầu ngày {formatDate(data.target_date)} dự kiến không vượt quá trong{" "}
      {formatShare(data.alpha)} trường hợp:{" "}
      <strong className="t-strong">{formatQuantity(data.recommended_qty, data.unit)}</strong>.
      {median && <> Mức giữa (50%) là {formatQuantity(median.value, data.unit)}.</>}
    </p>
  );
}

/** Giả định do API trả về, hiển thị cạnh kết quả. */
function Assumptions({ data }: { data: ProductRecommendation }) {
  const { delivery, carryover_stock, pack_rounding } = data.assumptions;
  const notApplied = [
    carryover_stock === "not_applied" && "chưa trừ hàng tồn",
    pack_rounding === "not_applied" && "chưa làm tròn theo thùng hoặc bó",
  ].filter(Boolean);

  return (
    <div className="mt-2 border-t-[0.5px] border-separator pt-3">
      <p className="t-footnote max-w-prose text-label-secondary">
        {delivery === "before_opening" && "Giả định hàng về trước giờ mở cửa. "}
        {notApplied.length > 0 && `Mức này ${notApplied.join(" và ")}.`}
      </p>
    </div>
  );
}
