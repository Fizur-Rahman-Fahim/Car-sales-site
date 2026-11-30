#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

[[ -f .env.production ]] || {
  echo "Copy deploy/env.production.example to .env.production first." >&2
  exit 1
}

compose=(docker compose --profile tools --env-file .env.production -f docker-compose.prod.yml)
"${compose[@]}" run --rm certbot renew --webroot -w /var/www/certbot --quiet
"${compose[@]}" exec -T nginx nginx -s reload
