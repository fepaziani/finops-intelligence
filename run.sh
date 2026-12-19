#!/bin/sh
set -eu
python -m finops.ingest
python -m finops.aggregate
python -m finops.load
dbt build --project-dir warehouse --profiles-dir warehouse
python -m finops.publish
python -m finops.reports
if [ "${1:-}" = build ]; then exit 0; fi
exec python -m uvicorn finops.api:app --host "${APP_HOST:-127.0.0.1}" --port 8000
