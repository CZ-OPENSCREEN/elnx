#!/usr/bin/env bash
set -euo pipefail

if ! test -e manage.py && test -e playwright.config.ts; then
        cd ..
fi

if ! test -e manage.py; then
        echo "Please run this script from the repository root directory"
        exit 1
fi

export DJANGO_SETTINGS_MODULE=ci.settings_local_ci

if test -z "$PGHOST"; then
        echo "Please configure PostgreSQL connection via PGPASSWORD, PGHOST, PGPORT, [PGUSER, PGDATABASE] env variables"
fi

django_pid=""
cleanup() {
        if test -n "$django_pid"; then
                kill "$django_pid" 2> /dev/null || true
        fi
        rm -rf "$XDG_RUNTIME_DIR/uitest" || true
}
trap cleanup EXIT

# Chromium hacks
mkdir -p "$XDG_RUNTIME_DIR/uitest/xdg-cache" "$XDG_RUNTIME_DIR/uitest/xdg-config"
export XDG_CONFIG_HOME="$XDG_RUNTIME_DIR/uitest/xdg-config"
export XDG_CACHE_HOME="$XDG_RUNTIME_DIR/uitest/xdg-cache"

FRONTEND_PROJECT="elnx/frontend"

echo "== building $FRONTEND_PROJECT bundle =="
(cd "$FRONTEND_PROJECT" && npm run build -- --logLevel error)

echo "== collecting static files =="
uv run ./manage.py collectstatic --noinput > /dev/null

echo "== initializing test DB =="
uv run ./manage.py init_test_db --clear

echo "== starting Django =="
uv run ./manage.py runserver --noreload --insecure 127.0.0.1:8000 &
django_pid=$!

cd uitests
test -d node_modules || npm ci

connection_attempt=0
until curl -sf -o /dev/null http://localhost:8000/login; do
        sleep 0.1
        connection_attempt=$((connection_attempt+1))
        if ((connection_attempt > 600)); then
                echo "Could not connect to django server in time"
                exit 6
        fi
done
echo "Django up after $connection_attempt attempts"

npm run test -- "$@"
