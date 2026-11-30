#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

backup_file="${1:?Usage: restore_postgres.sh BACKUP_FILE}"
media_file="${2:-}"
ENV_FILE="${RESTORE_ENV_FILE:-.env.restore}"
[[ -f "$backup_file" ]] || {
  echo "Backup file not found: $backup_file" >&2
  exit 1
}
[[ -f "$ENV_FILE" ]] || {
  echo "Create an isolated restore environment file at $ENV_FILE first." >&2
  exit 1
}
[[ "${RESTORE_CONFIRM:-}" == "I_VERIFIED_THIS_IS_AN_ISOLATED_DATABASE" ]] || {
  echo "Set RESTORE_CONFIRM=I_VERIFIED_THIS_IS_AN_ISOLATED_DATABASE only after verifying the target." >&2
  exit 1
}
gzip -t "$backup_file"
if [[ -n "$media_file" ]]; then
  [[ -f "$media_file" ]] || {
    echo "Media backup file not found: $media_file" >&2
    exit 1
  }
  gzip -t "$media_file"
fi

compose=(docker compose --project-name carsales-restore --env-file "$ENV_FILE" -f docker-compose.prod.yml)
"${compose[@]}" up -d db
ready=false
for _ in {1..30}; do
  if "${compose[@]}" exec -T db sh -c \
    'pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"' >/dev/null 2>&1; then
    ready=true
    break
  fi
  sleep 2
done
[[ "$ready" == true ]] || {
  echo "Isolated restore database did not become ready." >&2
  exit 1
}
"${compose[@]}" exec -T db sh -c \
  'pg_restore --clean --if-exists --no-owner --single-transaction -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
  < <(gzip -dc "$backup_file")
if [[ -n "$media_file" ]]; then
  "${compose[@]}" run --rm --no-deps -T backend \
    tar -xzf - -C /app/media < <(gzip -dc "$media_file")
fi

printf 'Restored %s into the isolated carsales-restore database project.\n' "$backup_file"
if [[ -n "$media_file" ]]; then
  printf 'Restored media from %s.\n' "$media_file"
fi
