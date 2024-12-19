#!/bin/sh

if [ "${DATABASE:-postgres}" = "postgres" ]
then
    echo "Waiting for postgres..."

    while ! nc -z $DATABASE_HOST ${DATABASE_PORT:-5432}; do
      sleep 0.1
    done

    echo "PostgreSQL started"
fi

if [ "$SKIP_MIGRATE" != "1" ]
then
    python manage.py migrate
fi

if [ "$SKIP_STATIC" != "1" ]
then
    python manage.py get_static
fi

exec "$@"