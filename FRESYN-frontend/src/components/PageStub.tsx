import type { ReactNode } from "react";

/** Khung tạm cho màn hình chưa dựng (F2 thay bằng màn thật). */
export default function PageStub({
  title,
  description,
  children,
}: {
  title: string;
  description: string;
  children?: ReactNode;
}) {
  return (
    <section>
      <h1 className="t-large-title t-strong">{title}</h1>
      <p className="t-prose mt-2 max-w-prose text-label-secondary">{description}</p>
      {children && <div className="mt-6">{children}</div>}
    </section>
  );
}
