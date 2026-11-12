import { useId, useState } from "react";
import { parseCost } from "../lib/costs";

/** Ô nhập một chi phí. Giá trị đang gõ là chuỗi thô; việc đọc thành số nằm ở lib/costs. */
export default function CostField({
  label,
  hint,
  suffix,
  value,
  disabled,
  onChange,
}: {
  label: string;
  hint: string;
  suffix: string;
  value: string;
  disabled?: boolean;
  onChange: (value: string) => void;
}) {
  const id = useId();
  const [touched, setTouched] = useState(false);
  const parsed = parseCost(value);
  // Giá trị sai được báo ngay; ô trống chỉ báo sau khi người dùng đã rời ô.
  const error = parsed.ok ? null : (parsed.error ?? (touched ? "Nhập một số lớn hơn 0." : null));

  return (
    <div>
      <label htmlFor={id} className="t-subhead t-strong block">{label}</label>
      <p id={`${id}-hint`} className="t-footnote mt-0.5 text-label-secondary">{hint}</p>
      <div className="relative mt-2">
        <input
          id={id}
          className="field tabular pr-24"
          type="text"
          inputMode="decimal"
          autoComplete="off"
          value={value}
          disabled={disabled}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? `${id}-hint ${id}-error` : `${id}-hint`}
          onChange={(event) => onChange(event.target.value)}
          onBlur={() => setTouched(true)}
        />
        <span
          aria-hidden="true"
          className="t-subhead pointer-events-none absolute inset-y-0 right-4 flex items-center text-label-secondary"
        >
          {suffix}
        </span>
      </div>
      {error && (
        <p id={`${id}-error`} className="field-error" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
