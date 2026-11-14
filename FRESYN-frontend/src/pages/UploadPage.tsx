import { useEffect, useId, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  ApiError,
  getRun,
  retryRun,
  uploadDataset,
  type DatasetSummary,
  type RunStatus,
} from "../api";
import Icon from "../components/Icon";
import Notice from "../components/Notice";
import { ErrorState, LoadingBlock, errorMessage, isNoDataError } from "../components/StateBlocks";
import { validateCsvFile } from "../lib/file";
import { ACTIVE_KEY, RESULTS_KEY, useActiveDataset } from "../lib/scope";
import { formatDate, formatFileSize, formatNumber } from "../lib/format";
import { csvErrorHelp, fileRejectLabel, runErrorLabel, stepLabel } from "../lib/labels";

const POLL_INTERVAL_MS = 1500;
const TRACKED_KEY = "fresyn-tracked-run";
const STEP_ORDER = ["recovery", "features", "backtest", "forecast", "validate"];

/** Lượt đang theo dõi: luôn hỏi đúng cặp ID nhận từ lần tải lên hoặc chạy lại. */
interface TrackedRun {
  datasetId: number;
  runId: number;
  summary: DatasetSummary | null;
}

/** Nhớ lượt đang theo dõi trong phiên, để tải lại trang giữa chừng vẫn thấy tiến độ. Không có bộ nhớ phiên thì bỏ qua. */
const isId = (value: unknown): value is number => typeof value === "number" && Number.isSafeInteger(value) && value > 0;

function readSummary(value: unknown): DatasetSummary | null {
  const s = value as Partial<DatasetSummary> | null;
  return s && typeof s.rows === "number" && typeof s.products === "number" &&
    typeof s.date_min === "string" && typeof s.date_max === "string"
    ? { rows: s.rows, products: s.products, date_min: s.date_min, date_max: s.date_max }
    : null;
}

function readTracked(): TrackedRun | null {
  try {
    const parsed = JSON.parse(globalThis.sessionStorage?.getItem(TRACKED_KEY) ?? "null");
    return isId(parsed?.datasetId) && isId(parsed?.runId)
      ? { datasetId: parsed.datasetId, runId: parsed.runId, summary: readSummary(parsed.summary) }
      : null;
  } catch {
    return null;
  }
}

function writeTracked(tracked: TrackedRun | null) {
  try {
    if (tracked) globalThis.sessionStorage?.setItem(TRACKED_KEY, JSON.stringify(tracked));
    else globalThis.sessionStorage?.removeItem(TRACKED_KEY);
  } catch {
    // Bỏ qua: chỉ mất khả năng nhớ tiến độ qua lần tải lại.
  }
}

export default function UploadPage() {
  const queryClient = useQueryClient();
  const [file, setFile] = useState<File | null>(null);
  const [tracked, setTracked] = useState<TrackedRun | null>(readTracked);
  const fileError = file ? validateCsvFile(file) : null;

  const upload = useMutation({
    mutationFn: (selected: File) => uploadDataset(selected),
    onMutate: () => setTracked(null),
    onSuccess: (accepted) =>
      setTracked({ datasetId: accepted.dataset_id, runId: accepted.run_id, summary: accepted.summary }),
  });

  const retry = useMutation({
    mutationFn: retryRun,
    onSuccess: (accepted) =>
      setTracked((current) => ({
        datasetId: accepted.dataset_id,
        runId: accepted.run_id,
        summary: current?.summary ?? null,
      })),
  });

  // Hỏi trạng thái đúng lượt cho tới khi xong. Rời màn hình thì truy vấn tự dừng.
  const run = useQuery({
    queryKey: ["datasets", tracked?.datasetId, "runs", tracked?.runId],
    queryFn: ({ signal }) => getRun(tracked!.datasetId, tracked!.runId, { signal }),
    enabled: tracked !== null,
    // Dừng hỏi khi xong hoặc khi lượt không còn tồn tại (404/422); lỗi mạng tạm thời thì vẫn hỏi tiếp.
    refetchInterval: (query) =>
      isFinished(query.state.data) || isGone(query.state.error) ? false : POLL_INTERVAL_MS,
  });
  // Lượt đã nhớ mà Backend không còn biết (đổi cơ sở dữ liệu, dữ liệu bị xóa): bỏ đi, không hiện lỗi khó hiểu.
  const runGone = isGone(run.error);
  useEffect(() => {
    if (runGone) setTracked(null);
  }, [runGone]);

  // Lượt mới thành công thì kết quả đang hiển thị được thay: đọc lại bộ dữ liệu và sản phẩm.
  const succeeded = run.data?.status === "succeeded";
  useEffect(() => {
    if (!succeeded) return;
    void queryClient.invalidateQueries({ queryKey: ACTIVE_KEY });
    void queryClient.invalidateQueries({ queryKey: RESULTS_KEY });
  }, [succeeded, queryClient]);

  // Đã xong thành công thì không cần nhớ nữa: dữ liệu đang dùng đã được thay.
  useEffect(() => writeTracked(succeeded ? null : tracked), [tracked, succeeded]);

  const processing = tracked !== null && !isFinished(run.data) && !run.isError;
  const busy = upload.isPending || retry.isPending || processing;

  return (
    <div className="mx-auto max-w-[1240px]">
      <header>
        <h1 className="t-large-title t-strong text-label-accent">Nhập dữ liệu</h1>
        <p className="t-prose mt-2 max-w-prose text-label-secondary">
          Tải tệp CSV lịch sử bán hàng để hệ thống ước lượng nhu cầu và gợi ý lượng nhập.
        </p>
      </header>

      <ol className="t-subhead mt-6 flex flex-wrap items-center gap-x-3 gap-y-2 text-label-secondary" aria-label="Các bước">
        {["Chọn tệp CSV", "Hệ thống kiểm tra và dự báo", "Xem đơn nhập ngày mai"].map((label, index) => (
          <li key={label} className="flex items-center gap-3">
            {index > 0 && <span aria-hidden="true" className="hidden h-px w-8 bg-separator sm:block" />}
            <span className="flex items-center gap-2">
              <span
                aria-hidden="true"
                className="t-footnote tabular flex size-6 items-center justify-center rounded-full bg-fill-active font-semibold text-label-accent"
              >
                {index + 1}
              </span>
              {label}
            </span>
          </li>
        ))}
      </ol>

      <div className="mt-8 grid gap-8 lg:grid-cols-[minmax(0,1fr)_380px] lg:items-start">
        <div className="space-y-4">
          <section aria-labelledby="upload-title">
            <h2 id="upload-title" className="group-title">Tải tệp mới</h2>
            <form
              className="card space-y-6"
              onSubmit={(event) => {
                event.preventDefault();
                if (file && !fileError && !busy) upload.mutate(file);
              }}
            >
              <FilePicker file={file} error={fileError} disabled={busy} onChange={setFile} />

              <Notice tone="info" title="Mỗi lần tải là một bản chụp đầy đủ">
                Khi xử lý xong, tệp mới thay toàn bộ dữ liệu đang dùng, nên tệp cần chứa cả lịch sử cũ. Nếu xử lý
                lỗi, kết quả hiện tại vẫn được giữ.
              </Notice>

              <div className="flex flex-wrap items-center gap-x-2 gap-y-3">
                <button type="submit" className="btn btn-filled btn-lg" disabled={!file || !!fileError || busy}>
                  Tải lên và xử lý
                </button>
                <a href="/Mau-CSV-0.1.csv" download className="btn btn-plain">
                  <Icon name="download" size={18} />
                  Tải tệp mẫu
                </a>
              </div>
            </form>
          </section>

          <div aria-live="polite" className="space-y-4 empty:hidden">
            {upload.isPending && <Progress title="Đang gửi tệp…" detail={file?.name} />}
            {upload.isError && <UploadError error={upload.error} />}
            {tracked && (
              <RunProgress
                tracked={tracked}
                run={run.data}
                error={run.error}
                retrying={retry.isPending}
                retryError={retry.error}
                onRetry={() => retry.mutate(tracked.datasetId)}
                onRefetch={() => void run.refetch()}
              />
            )}
          </div>
        </div>

        <aside className="space-y-8 lg:sticky lg:top-24">
          <ActiveDataset />
          <CsvGuide />
        </aside>
      </div>
    </div>
  );
}

function isGone(error: unknown): boolean {
  return error instanceof ApiError && (error.status === 404 || error.status === 422);
}

function isFinished(run: RunStatus | undefined): boolean {
  return run?.status === "succeeded" || run?.status === "failed";
}

function ActiveDataset() {
  const active = useActiveDataset();

  return (
    <section aria-labelledby="active-title">
      <h2 id="active-title" className="group-title">Dữ liệu đang dùng</h2>
      {active.isPending ? (
        <LoadingBlock label="Đang đọc bộ dữ liệu đang dùng" lines={2} />
      ) : active.isError ? (
        isNoDataError(active.error) ? (
          <div className="card">
            <p className="t-headline">Chưa có dữ liệu</p>
            <p className="t-subhead mt-1 text-label-secondary">
              Tải tệp CSV đầu tiên để bắt đầu. Bạn có thể dùng tệp mẫu.
            </p>
          </div>
        ) : (
          <ErrorState error={active.error} onRetry={() => void active.refetch()} />
        )
      ) : (
        // List nhóm kiểu Cài đặt: tên tệp ở đầu, các thông số dạng nhãn–giá trị, hàng cuối dẫn tới sản phẩm.
        <div className="list">
          <div className="row py-3 [--inset:64px]">
            <span className="row-icon">
              <Icon name="document" size={20} />
            </span>
            <span className="min-w-0 flex-1">
              <span className="t-headline block break-words text-label-accent">{active.data.file_name}</span>
              <span className="t-footnote tabular block text-label-secondary">
                Tải lên ngày {formatDate(active.data.uploaded_at)}
              </span>
            </span>
          </div>
          <InfoRow label="Mặt hàng" value={formatNumber(active.data.summary.products)} />
          <InfoRow label="Số dòng" value={formatNumber(active.data.summary.rows)} />
          <InfoRow
            label="Khoảng ngày"
            value={`${formatDate(active.data.summary.date_min)} – ${formatDate(active.data.summary.date_max)}`}
          />
          <Link to="/san-pham" className="row font-medium text-tint">
            <span className="flex-1">Xem sản phẩm</span>
            <Icon name="chevron" size={16} className="text-label-tertiary" />
          </Link>
        </div>
      )}
    </section>
  );
}

function InfoRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="row t-subhead justify-between">
      <span>{label}</span>
      <span className="tabular text-right text-label-secondary">{value}</span>
    </div>
  );
}

function FilePicker({
  file,
  error,
  disabled,
  onChange,
}: {
  file: File | null;
  error: string | null;
  disabled: boolean;
  onChange: (file: File | null) => void;
}) {
  const inputId = useId();
  const errorId = useId();
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  return (
    <div>
      <div
        onDragOver={(event) => {
          if (disabled) return;
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setDragging(false);
          if (!disabled) onChange(event.dataTransfer.files?.[0] ?? null);
        }}
        className={`flex flex-col items-center gap-4 rounded-[var(--radius-lg)] border-2 px-6 py-10 text-center transition-colors sm:py-12 ${
          dragging
            ? "border-tint bg-fill-active"
            : file
              ? "border-accent-line bg-fill"
              : "border-dashed border-separator bg-surface"
        }`}
      >
        <span
          aria-hidden="true"
          className="flex size-14 items-center justify-center rounded-full bg-surface-elevated text-tint shadow-[var(--shadow-float)]"
        >
          <Icon name={file ? "check" : "document"} size={26} />
        </span>
        {/* Ô chọn tệp gốc được ẩn khỏi mắt nhưng vẫn nhận bàn phím; nhãn hiện vòng focus thay nó. */}
        <input
          ref={inputRef}
          id={inputId}
          type="file"
          accept=".csv,text/csv"
          className="peer sr-only"
          disabled={disabled}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? errorId : undefined}
          onChange={(event) => onChange(event.target.files?.[0] ?? null)}
        />
        <div className="min-w-0 max-w-full">
          {file ? (
            <>
              <p className="t-headline break-words text-label-accent">{file.name}</p>
              <p className="t-subhead tabular mt-1 text-label-secondary">{formatFileSize(file.size)} · sẵn sàng tải lên</p>
            </>
          ) : (
            <>
              <p className="t-headline text-label-accent">Kéo thả tệp CSV vào đây</p>
              <p className="t-subhead mt-1 text-label-secondary">hoặc chọn từ máy, tối đa 20 MB</p>
            </>
          )}
        </div>
        <label
          htmlFor={inputId}
          className="btn btn-tinted cursor-pointer peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-[var(--focus)] peer-disabled:pointer-events-none peer-disabled:opacity-35"
        >
          {file ? "Chọn tệp khác" : "Chọn tệp CSV"}
        </label>
      </div>
      {error && (
        <p id={errorId} className="field-error mt-2 font-medium" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}

function CsvGuide() {
  return (
    <details className="card group t-subhead py-2">
      <summary className="flex min-h-[var(--hit)] cursor-pointer list-none items-center justify-between gap-2 font-semibold text-label [&::-webkit-details-marker]:hidden">
        Tệp cần những cột nào?
        <Icon name="chevron" size={16} className="text-label-tertiary transition-transform group-open:rotate-90" />
      </summary>
      <div className="space-y-2 pb-4 pt-1 text-label-secondary">
        <p>Tệp lưu UTF-8, ngăn cột bằng dấu phẩy, dòng đầu là tên cột. Mỗi mã hàng một dòng cho mỗi ngày.</p>
        <ul className="list-disc space-y-1 pl-5">
          <li><code>product_code</code>: mã hàng.</li>
          <li><code>date</code>: ngày bán, dạng <code>YYYY-MM-DD</code>, ví dụ <code>2024-06-01</code>.</li>
          <li><code>sale_qty</code>: lượng bán trong ngày, dùng dấu chấm thập phân, ví dụ <code>2.5</code>.</li>
          <li><code>quantity_unit</code>: đơn vị bán (kg, bó, túi), giống nhau trên mọi dòng của một mã.</li>
          <li><code>product_name</code>: tên hàng, không bắt buộc.</li>
          <li>
            <code>hour_sale_00</code>…<code>hour_sale_23</code> và <code>hour_stockout_00</code>…<code>hour_stockout_23</code>:
            lượng bán và tình trạng hết hàng theo giờ, không bắt buộc. Nếu dùng thì phải đủ 24 cột. Ô hết hàng ghi{" "}
            <code>1</code> là hết, <code>0</code> là còn, để trống là chưa biết.
          </li>
        </ul>
      </div>
    </details>
  );
}

function Progress({ title, detail, value }: { title: string; detail?: string; value?: number }) {
  return (
    <div className="card" role="status">
      <p className="t-headline">{title}</p>
      {detail && <p className="t-subhead mt-1 break-words text-label-secondary">{detail}</p>}
      <div className="progress mt-4" aria-hidden="true">
        <i style={{ ["--value" as string]: `${Math.round((value ?? 0.08) * 100)}%` }} />
      </div>
    </div>
  );
}

function RunProgress({
  tracked,
  run,
  error,
  retrying,
  retryError,
  onRetry,
  onRefetch,
}: {
  tracked: TrackedRun;
  run: RunStatus | undefined;
  error: unknown;
  retrying: boolean;
  retryError: unknown;
  onRetry: () => void;
  onRefetch: () => void;
}) {
  if (error && !run) {
    return (
      <Notice tone="error" title="Chưa đọc được trạng thái xử lý" live>
        <p>{errorMessage(error)}</p>
        <button type="button" className="btn btn-gray btn-sm mt-3" onClick={onRefetch}>
          Thử lại
        </button>
      </Notice>
    );
  }

  if (run?.status === "succeeded") {
    return (
      <Notice tone="success" title="Đã xử lý xong" live>
        {tracked.summary && (
          <p className="tabular">
            {formatNumber(tracked.summary.products)} mặt hàng, dữ liệu từ {formatDate(tracked.summary.date_min)} đến{" "}
            {formatDate(tracked.summary.date_max)}. Kết quả mới đã thay kết quả trước đó.
          </p>
        )}
        <div className="mt-3 flex flex-wrap gap-2">
          <Link to="/don-nhap" className="btn btn-filled btn-sm">
            Xem đơn nhập ngày mai
          </Link>
          <Link to="/san-pham" className="btn btn-tinted btn-sm">
            Xem sản phẩm
          </Link>
        </div>
      </Notice>
    );
  }

  if (run?.status === "failed") {
    return (
      <Notice tone="error" title="Xử lý không thành công" live>
        <p>{runErrorLabel(run.error)} Kết quả đang dùng trước đó vẫn được giữ.</p>
        {retryError != null && <p className="mt-2 text-danger">{errorMessage(retryError)}</p>}
        <button type="button" className="btn btn-gray btn-sm mt-3" disabled={retrying} onClick={onRetry}>
          {retrying ? "Đang tạo lượt mới…" : "Chạy lại"}
        </button>
      </Notice>
    );
  }

  return <RunSteps run={run} />;
}

/** Các bước xử lý: bước đã xong có dấu tick, bước đang chạy nhấp nháy nhẹ, bước chờ để trống. */
function RunSteps({ run }: { run: RunStatus | undefined }) {
  const current = run?.status === "running" && run.step ? STEP_ORDER.indexOf(run.step) : -1;
  return (
    <div className="card" role="status">
      <p className="t-headline">Đang xử lý</p>
      <p className="t-subhead mt-1 text-label-secondary">
        {run?.status === "running" ? "Thường mất vài giây đến khoảng một phút." : "Đang chờ tới lượt…"}
      </p>
      <ol className="mt-4 space-y-2">
        {STEP_ORDER.map((step, index) => {
          const state = index < current ? "done" : index === current ? "active" : "pending";
          return (
            <li
              key={step}
              aria-current={state === "active" ? "step" : undefined}
              className={`t-subhead flex items-center gap-3 ${state === "pending" ? "text-label-secondary" : "text-label"}`}
            >
              <span
                aria-hidden="true"
                className={`flex size-6 shrink-0 items-center justify-center rounded-full ${
                  state === "done"
                    ? "bg-tint-fill text-white"
                    : state === "active"
                      ? "border-2 border-tint motion-safe:animate-pulse"
                      : "border border-separator"
                }`}
              >
                {state === "done" && <Icon name="check" size={14} />}
              </span>
              <span className={state === "active" ? "font-semibold" : ""}>{stepLabel(step)}</span>
              <span className="sr-only">{state === "done" ? ", xong" : state === "active" ? ", đang làm" : ", chờ"}</span>
            </li>
          );
        })}
      </ol>
    </div>
  );
}

interface CsvErrorRow {
  row?: unknown;
  column?: unknown;
  code?: unknown;
}

function UploadError({ error }: { error: unknown }) {
  if (error instanceof ApiError && error.code === "csv_invalid" && Array.isArray(error.details)) {
    const rows = error.details as CsvErrorRow[];
    const total = error.totalErrors ?? rows.length;
    return (
      <div className="space-y-3" role="alert">
        <Notice tone="error" title={`Tệp có ${formatNumber(total)} lỗi, chưa nhập được`}>
          Sửa các lỗi trong tệp rồi tải lại. Dữ liệu đang dùng không thay đổi.
          {total > rows.length && ` Bảng dưới đây hiện ${formatNumber(rows.length)} lỗi đầu tiên.`}
        </Notice>
        {/* Bảng dài cuộn trong khung riêng để trang không kéo dài hàng nghìn điểm ảnh. */}
        <div className="card max-h-[28rem] overflow-auto p-0" tabIndex={0} role="region" aria-label="Danh sách lỗi trong tệp">
          <table className="t-subhead w-full border-collapse text-left">
            <caption className="sr-only">Lỗi trong tệp theo dòng và cột</caption>
            <thead className="t-footnote sticky top-0 bg-surface-elevated text-label-secondary">
              <tr>
                <th scope="col" className="px-4 py-3 font-normal">Dòng</th>
                <th scope="col" className="px-4 py-3 font-normal">Cột</th>
                <th scope="col" className="px-4 py-3 font-normal">Cách sửa</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((item, index) => (
                <tr key={index} className="border-t-[0.5px] border-separator align-top">
                  <td className="tabular px-4 py-2.5">{typeof item.row === "number" ? item.row : "—"}</td>
                  <td className="px-4 py-2.5">
                    {typeof item.column === "string" && item.column ? <code>{item.column}</code> : "—"}
                  </td>
                  <td className="px-4 py-2.5">{csvErrorHelp(String(item.code ?? ""))}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  }

  if (error instanceof ApiError && error.code === "file_rejected") {
    const reason = (error.details as { reason?: unknown } | null | undefined)?.reason;
    return (
      <Notice tone="error" title="Tệp bị từ chối" live>
        {fileRejectLabel(reason)} Dữ liệu đang dùng không thay đổi.
      </Notice>
    );
  }

  if (error instanceof ApiError && error.code === "run_in_progress") {
    return (
      <Notice tone="warning" title="Đang có một lượt xử lý khác" live>
        Mỗi cửa hàng chỉ xử lý một tệp tại một thời điểm. Chờ lượt hiện tại xong rồi tải lại.
      </Notice>
    );
  }

  return (
    <Notice tone="error" title="Chưa gửi được tệp" live>
      {errorMessage(error)}
    </Notice>
  );
}
