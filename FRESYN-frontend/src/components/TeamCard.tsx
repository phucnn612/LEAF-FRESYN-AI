import { useState, type CSSProperties } from "react";
import type { TeamMember } from "../config/team";
import Icon from "./Icon";

/** Thẻ thành viên: ảnh chân dung bo đồng tâm với thẻ, tên và vai trò, một dòng mô tả. */
export default function TeamCard({ member, style }: { member: TeamMember; style?: CSSProperties }) {
  const [imgError, setImgError] = useState(false);

  return (
    <article
      className="flex h-full flex-col rounded-[var(--radius-xl)] border border-separator bg-surface-elevated p-3"
      style={style}
    >
      {/* Ảnh 4:5, bo 20px trong thẻ bo 28px có đệm 12px: các góc đồng tâm. */}
      <div className="relative aspect-[4/5] w-full overflow-hidden rounded-[var(--radius-lg)] bg-fill-secondary">
        {!imgError && member.image ? (
          <img
            src={member.image}
            alt={`Chân dung ${member.name}, ${member.role}`}
            className={`size-full select-none object-cover ${member.objectPosition ?? "object-top"}`}
            onError={() => setImgError(true)}
            loading="lazy"
          />
        ) : (
          <div
            className="flex size-full flex-col items-center justify-center gap-2 p-4 text-center text-label-secondary"
            role="img"
            aria-label={`Chân dung ${member.name} (chưa có ảnh)`}
          >
            <Icon name="user" size={40} />
            <span className="t-footnote">Ảnh đang cập nhật</span>
          </div>
        )}
      </div>

      <div className="flex flex-1 flex-col px-3 pb-3 pt-5">
        <h3 className="t-headline text-label-accent">{member.name}</h3>
        <p className="t-subhead mt-0.5 font-medium text-tint">{member.role}</p>
        <p className="t-subhead mt-3 text-label-secondary">{member.focus}</p>
      </div>
    </article>
  );
}
