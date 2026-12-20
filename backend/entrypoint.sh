#!/bin/sh
set -e
# Apply database migrations, then start the API. $PORT is set by hosts such as Render.
alembic upgrade head
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
