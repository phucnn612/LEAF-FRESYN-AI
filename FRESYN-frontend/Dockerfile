# Frontend FRESYN: build tĩnh bằng Vite rồi phục vụ bằng nginx. Compose: FRESYN-infra/docker-compose.frontend.yml.
# Đã build và chạy thử qua Compose ngày 12/11/2026 (xem FE-handoff.md).
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# Địa chỉ API được nướng vào bản build. Từ trình duyệt, Backend trong Compose là cổng đã mở ra máy chủ.
ARG VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
RUN npm run build

FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
