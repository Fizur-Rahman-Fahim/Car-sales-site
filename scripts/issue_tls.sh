#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

: "${DOMAIN:?Set DOMAIN in .env.production and export it before running this script}"
: "${CERTBOT_EMAIL:?Set CERTBOT_EMAIL in .env.production and export it before running this script}"
[[ -f .env.production ]] || {
  echo "Copy deploy/env.production.example to .env.production first." >&2
  exit 1
}

docker compose --env-file .env.production -f docker-compose.prod.yml \
  --profile tools run --rm --service-ports certbot certonly \
  --standalone --preferred-challenges http-01 \
  --domain "$DOMAIN" --email "$CERTBOT_EMAIL" \
  --agree-tos --no-eff-email
