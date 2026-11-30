#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

ENV_FILE="${ENV_FILE:-.env.production}"
BACKUP_DIR="${BACKUP_DIR:-$ROOT_DIR/backups}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"
[[ -f "$ENV_FILE" ]] || {
  echo "Environment file not found: $ENV_FILE" >&2
  exit 1
}
[[ "$RETENTION_DAYS" =~ ^[0-9]+$ ]] || {
  echo "RETENTION_DAYS must be a non-negative integer." >&2
  exit 1
}

mkdir -p "$BACKUP_DIR"
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
backup_file="$BACKUP_DIR/carsales-$stamp.dump.gz"
media_file="$BACKUP_DIR/carsales-$stamp-media.tar.gz"
temporary_file="$(mktemp "$BACKUP_DIR/.carsales-$stamp.XXXXXX")"
temporary_media="$(mktemp "$BACKUP_DIR/.carsales-media-$stamp.XXXXXX")"
trap 'rm -f "$temporary_file" "$temporary_media"' EXIT

docker compose --env-file "$ENV_FILE" -f docker-compose.prod.yml \
  exec -T db sh -c 'pg_dump --format=custom --no-owner --no-acl -U "$POSTGRES_USER" "$POSTGRES_DB"' \
  | gzip -c > "$temporary_file"
docker compose --env-file "$ENV_FILE" -f docker-compose.prod.yml \
  exec -T backend tar -czf - -C /app/media . > "$temporary_media"
gzip -t "$temporary_file"
gzip -t "$temporary_media"
mv "$temporary_file" "$backup_file"
mv "$temporary_media" "$media_file"
find "$BACKUP_DIR" -type f -name 'carsales-*.dump.gz' \
  -mtime "+$RETENTION_DAYS" -delete
find "$BACKUP_DIR" -type f -name 'carsales-*-media.tar.gz' \
  -mtime "+$RETENTION_DAYS" -delete

printf 'Created verified database backup: %s\n' "$backup_file"
printf 'Created verified media backup: %s\n' "$media_file"
