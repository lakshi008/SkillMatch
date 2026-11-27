#!/bin/sh
# api       -> run migrations, optionally pull published indexes, then serve the API
# <other>   -> run migrations, then pass through (e.g. "skillmatch pipeline")
set -e
skillmatch init-db
if [ "$1" = "api" ]; then
  if [ "${PULL_ARTIFACTS_ON_START:-false}" = "true" ]; then
    # Ephemeral-disk hosts: fetch the newest indexes from Postgres. Never block startup.
    skillmatch pull-artifacts || echo "pull-artifacts failed; starting without an index"
  fi
  exec uvicorn skillmatch_api.main:app --host 0.0.0.0 --port "${PORT:-8000}" \
       --workers "${WEB_CONCURRENCY:-1}" --proxy-headers --forwarded-allow-ips="*"
fi
exec "$@"
