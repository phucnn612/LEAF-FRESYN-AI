#!/bin/sh
# Run from any directory; no local Python, .env or application database required.
set -eu
infra_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
project="fresyn-delivery-check-$$"
compose() {
  docker compose --env-file /dev/null -p "$project" \
    -f "$infra_dir/docker-compose.delivery-test.yml" "$@"
}
cleanup() {
  compose down --remove-orphans
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
printf 'Acceptance revision: '
git -C "$infra_dir/.." rev-parse HEAD
uname -sm
docker version --format 'Docker server: {{.Server.Version}} / {{.Server.Os}} / {{.Server.Arch}}'
docker compose version
compose config --quiet
compose build backend_check
compose up -d --wait db_test
compose run --rm --no-deps backend_check
printf 'Delivery acceptance: PASS\n'
