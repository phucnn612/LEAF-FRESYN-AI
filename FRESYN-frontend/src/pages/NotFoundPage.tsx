import { Link } from "react-router-dom";
import PageStub from "../components/PageStub";

export default function NotFoundPage() {
  return (
    <PageStub title="Không tìm thấy trang" description="Địa chỉ này không tồn tại.">
      <Link to="/tai-du-lieu">Về trang Nhập dữ liệu</Link>
    </PageStub>
  );
}
