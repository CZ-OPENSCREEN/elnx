#!/bin/sh

if [ "$DATABASE" = "postgres" ]
then
    echo "Waiting for postgres..."

    while ! nc -z $DATABASE_HOST $DATABASE_PORT; do
      sleep 0.1
    done

    echo "PostgreSQL started"
fi

# python manage.py flush --no-input
if [ "$SKIP_MIGRATE" != "1" ]
then
    python manage.py migrate
fi

if [ "$SKIP_STATIC" != "1" ]
then
    python manage.py get_static
fi

exec "$@"