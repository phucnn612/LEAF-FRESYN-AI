#!/bin/sh
# Khởi động bản demo local (PostgreSQL + Backend + Frontend) bằng một lệnh.
# Chạy từ bất kỳ thư mục nào: sh FRESYN-infra/scripts/demo.sh
# Dừng: sh FRESYN-infra/scripts/demo.sh stop   (giữ dữ liệu, không xóa volume)
# Chạy tách khỏi DB đang dùng: COMPOSE_PROJECT_NAME=fresyn-thu FRESYN_ENV_FILE=/tmp/thu.env sh ...
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
env_file="${FRESYN_ENV_FILE:-$root/FRESYN-backend/.env}"

compose() {
  docker compose --env-file "$env_file" \
    -f "$root/FRESYN-infra/docker-compose.yml" \
    -f "$root/FRESYN-infra/docker-compose.backend.yml" \
    -f "$root/FRESYN-infra/docker-compose.frontend.yml" "$@"
}

if [ "${1:-}" = "stop" ]; then
  compose stop
  exit 0
fi

if [ ! -f "$env_file" ]; then
  cp "$root/FRESYN-backend/.env.example" "$env_file"
  echo "Đã tạo $env_file từ .env.example."
fi

compose config --quiet
compose build backend frontend
compose up -d --wait db
compose run --rm -T --no-deps backend python -m alembic upgrade head

if ! grep -Eq '^STORE_ID=[0-9]+' "$env_file"; then
  output=$(compose run --rm -T --no-deps backend \
    python -m app.init_store --name "Fresyn demo" --timezone "Asia/Ho_Chi_Minh")
  store_id=$(printf '%s\n' "$output" | sed -n 's/.*STORE_ID=\([0-9][0-9]*\).*/\1/p')
  if [ -z "$store_id" ]; then
    echo "Không đọc được STORE_ID từ init_store:" >&2
    printf '%s\n' "$output" >&2
    exit 1
  fi
  printf '\nSTORE_ID=%s\n' "$store_id" >> "$env_file"
  echo "Đã tạo cửa hàng demo và ghi STORE_ID=$store_id vào $env_file."
fi

compose up -d --wait backend frontend
echo
echo "Fresyn đã chạy:"
frontend_port=$(compose port frontend 80 | sed 's/.*://')
backend_port=$(compose port backend 8000 | sed 's/.*://')
echo "  Giao diện: http://localhost:$frontend_port"
echo "  API:       http://127.0.0.1:$backend_port/docs"
echo "  CSV mẫu:   FRESYN-ml/tests/fixtures/freshretailnet_train_sample.csv"
echo "Dừng: sh FRESYN-infra/scripts/demo.sh stop"
