#!/usr/bin/env bash

# Ensure all Django migrations are up-to-date with the model definitions.
# `makemigrations --check` exits with a non-zero status if any migration
# files are missing or would need to be generated.

set -euo pipefail

export DJANGO_SETTINGS_MODULE=ci.settings_local_ci
export PGDATABASE='screenx_ci_migration_check'

psql -h host.containers.internal -p 5432 -U postgres -d postgres -c "create database $PGDATABASE;"

if ! uv run python manage.py makemigrations --check --dry-run --noinput; then
    echo "ERROR: migrations are missing or out of date."
    echo "Run the following command to generate the missing migrations:"
    echo "    uv run python manage.py makemigrations"
    exit 1
fi

echo "OK: migrations are up-to-date."
