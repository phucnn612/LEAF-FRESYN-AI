import { useState } from "react";
import type { TeamMember } from "../config/team";
import Icon from "./Icon";

export default function TeamCard({
  member,
  delay = 0,
}: {
  member: TeamMember;
  delay?: number;
}) {
  const [imgError, setImgError] = useState(false);

  return (
    <div
      className="group flex flex-col h-full overflow-hidden rounded-xl border border-separator/80 bg-surface p-3.5 sm:p-4 shadow-2xs motion-card justify-between transition-all duration-300 hover:shadow-xs hover:border-[#237A60]/40"
      style={{ animationDelay: `${delay}ms` }}
    >
      {/* Khung ảnh chân dung chuẩn tỉ lệ 4:5, kích thước gọn gàng vừa vặn */}
      <div className="relative aspect-[4/5] w-full max-w-[165px] mx-auto overflow-hidden rounded-lg bg-gradient-to-b from-[#F8F9F6] to-[#EAF3EE] border border-separator/60 shadow-2xs">
        {!imgError && member.image ? (
          <img
            src={member.image}
            alt={`Chân dung ${member.name} - ${member.role}`}
            className="h-full w-full object-cover object-top transition-transform duration-500 group-hover:scale-103 select-none"
            onError={() => setImgError(true)}
            loading="lazy"
          />
        ) : (
          /* Placeholder chân dung trang nhã khi chưa có ảnh */
          <div
            className="flex h-full w-full flex-col items-center justify-center p-4 text-center"
            role="img"
            aria-label={`Chân dung ${member.name} (chưa cung cấp ảnh)`}
          >
            <div className="flex size-11 items-center justify-center rounded-full bg-surface border border-separator text-[#237A60] shadow-xs">
              <Icon name="user" size={22} />
            </div>
            <span className="mt-2 inline-flex items-center rounded px-2 py-0.5 text-[11px] font-medium bg-surface/90 text-label-secondary border border-separator">
              Đang cập nhật ảnh
            </span>
          </div>
        )}
      </div>

      {/* Thông tin thành viên vừa vặn, chuẩn mực học thuật */}
      <div className="mt-3.5 flex flex-1 flex-col justify-between space-y-2.5">
        <div>
          <h3 className="text-base sm:text-[1.0625rem] font-bold tracking-tight text-[#142D27] group-hover:text-[#237A60] transition-colors leading-snug">
            {member.name}
          </h3>
          <p className="mt-0.5 text-[11px] sm:text-xs font-semibold uppercase tracking-wider text-[#237A60]">
            {member.role}
          </p>
        </div>
        <p className="text-xs sm:text-[13px] leading-relaxed text-label-secondary border-t border-separator/70 pt-2.5">
          {member.focus}
        </p>
      </div>
    </div>
  );
}

