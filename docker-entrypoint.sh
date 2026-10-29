#!/usr/bin/env bash

set -euo pipefail

if [ "${DATABASE:-postgres}" = "postgres" ]
then
    echo "Waiting for postgres...";

    if [ -n "${DATABASE_HOST:-""}" ]
    then
        while ! nc -z "$DATABASE_HOST" "${DATABASE_PORT:-5432}"; do
          sleep 0.1
        done
        echo "PostgreSQL started";
        if [[ "${INIT_DB:-0}" == "1" && -n "${DATABASE_ROOT_PASSWORD:-""}" ]]
        then
            python docker_init_db.py
            python manage.py init_prod_db --if-empty
        fi
    else
        echo "Database not configured";
    fi




fi

if [ "${DJANGO_MIGRATE:-}" == "1" ]
then
    python manage.py migrate;
fi

if [ "${COLLECT_STATIC:-}" == "1" ]
then
    python manage.py get_static;
fi

python manage.py check --deploy

exec "$@"
