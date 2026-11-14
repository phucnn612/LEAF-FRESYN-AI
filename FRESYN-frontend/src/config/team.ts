/**
 * Cấu hình thông tin Đội ngũ phát triển FRESYN.
 * Nguồn dữ liệu từ docs/01-Tong-quan/Phan-cong-vai-tro.md và hồ sơ dự án FRESYN.
 *
 * Hướng dẫn thay thế ảnh thành viên:
 * 1. Thêm tệp ảnh định dạng .webp (khuyến nghị tỉ lệ 4:5) vào thư mục: FRESYN-frontend/public/team/
 * 2. Đặt tên tệp khớp với trường `image` bên dưới (ví dụ: member-03.webp)
 * 3. Nếu tệp ảnh chưa tồn tại hoặc bị lỗi tải, hệ thống sẽ tự động hiển thị khung placeholder silhouette chuẩn mực.
 */

export interface TeamMember {
  id: string;
  name: string;
  role: string;
  focus: string;
  image: string;
  objectPosition?: string;
  bio?: string;
}

export const TEAM_MEMBERS: TeamMember[] = [
  {
    id: "member-01",
    name: "Võ Chí Thành",
    role: "Phát triển hệ thống & Ứng dụng",
    focus: "Kiến trúc hệ thống, hợp đồng dữ liệu, Backend API và ứng dụng Frontend",
    image: "/team/member-01.webp",
    objectPosition: "object-top",
  },
  {
    id: "member-02",
    name: "Nguyễn Ngọc Phúc",
    role: "Phát triển mô hình AI",
    focus: "Mô-đun phục hồi nhu cầu bị che khuất và pipeline dự báo phân vị LightGBM",
    image: "/team/member-02.webp",
    objectPosition: "object-top",
  },
  {
    id: "member-03",
    name: "Phạm Quốc Cường",
    role: "Phân tích kinh tế & Sản phẩm",
    focus: "Mô hình kinh doanh, cấu trúc chi phí dư/thiếu Newsvendor và tài liệu dự án",
    image: "/team/member-03.webp",
    objectPosition: "object-top",
  },
];
