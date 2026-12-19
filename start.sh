#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ ! -e .env ]; then
  umask 077
  password=$(openssl rand -hex 32)
  printf 'POSTGRES_PASSWORD=%s\n' "$password" > .env
fi
if [ "${1:-}" = "--ai" ]; then exec docker compose -f compose.yaml -f compose.ai.yaml up --build; fi
exec docker compose up --build
