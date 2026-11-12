import { describe, expect, it } from "vitest";
import { ApiError } from "./errors";
import { buildUrl, parseError } from "./client";

describe("parseError", () => {
  it("đọc khuôn lỗi error.code/message/details của Backend", async () => {
    const body = { error: { code: "csv_invalid", message: "Tệp không hợp lệ", total_errors: 130, details: [{ row: 2 }] } };
    const error = await parseError(new Response(JSON.stringify(body), { status: 422 }));
    expect(error).toBeInstanceOf(ApiError);
    expect(error.status).toBe(422);
    expect(error.code).toBe("csv_invalid");
    expect(error.totalErrors).toBe(130);
    expect(error.details).toEqual([{ row: 2 }]);
  });

  it("trả mã chung khi phản hồi không đúng khuôn", async () => {
    const error = await parseError(new Response("<html>502</html>", { status: 502 }));
    expect(error.code).toBe("unexpected_response");
    expect(error.status).toBe(502);
  });
});

describe("buildUrl", () => {
  it("bỏ tham số undefined và giữ số 0", () => {
    expect(buildUrl("/x", { a: 0, b: undefined })).toMatch(/\/x\?a=0$/);
  });
});
