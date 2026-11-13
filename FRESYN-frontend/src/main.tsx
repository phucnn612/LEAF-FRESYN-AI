import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import App from "./App";
import "./styles/index.css";

// Giao diện mặc định là Notion Light (nền trắng); chỉ chuyển sang dark khi có ?theme=dark.
const theme = new URLSearchParams(window.location.search).get("theme");
document.documentElement.dataset.theme = theme === "dark" ? "dark" : "light";

// Lỗi API đã có khuôn thông điệp riêng; thử lại do người dùng bấm, không tự lặp.
const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false } },
});

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
);
