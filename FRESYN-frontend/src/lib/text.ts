/** Tìm không phân biệt hoa thường và dấu: "ca chua" khớp "Cà chua". */
export function normalize(text: string): string {
  return text.normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/gi, "d").toLowerCase();
}
