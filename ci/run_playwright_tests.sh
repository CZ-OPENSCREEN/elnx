#!/usr/bin/env bash

set -e
set -x


pushd frontend
    if ! npm ci; then
        npm ci --verbose || true
        npm install
        git diff
        exit 1
    fi
    npm run build
popd


export DJANGO_SETTINGS_MODULE=ci.settings_local_ci
export BASE_URL=http://localhost:8000

echo -e "\e[0Ksection_start:`date +%s`:section_uitest_db_init[collapsed=true]\r\e[0KUI test database init"

psql -h host.containers.internal -p 5432 -U postgres -c "create database screenx_ci;"
# psql -h host.containers.internal -p 5432 -U postgres -d screenx_ci -c "create extension rdkit; create extension unaccent;"

uv run ./manage.py init_test_db
uv run ./manage.py collectstatic --noinput

# Start Django server for JS tests in background
uv run coverage run --branch --source=. ./manage.py runserver 0.0.0.0:8000 --insecure &
DJANGO_PID=$!

connection_attempt=0
while ! curl http://localhost:8000 &> /dev/null; do
    sleep 0.1
    connection_attempt=$(($connection_attempt+1))
    if (( $connection_attempt > 600 )); then
        echo "Could not connect to django server in time"
        exit 6
    fi
done

echo -e "\e[0Ksection_end:`date +%s`:section_uitest_db_init\r\e[0K"

EXIT_CODE=0

# Run JS playwright tests
echo -e "\e[0Ksection_start:`date +%s`:section_uitest_js[collapsed=false]\r\e[0KRun JavaScript UI tests"
pushd playwright_tests
    npm ci
    NODE_TLS_REJECT_UNAUTHORIZED=0 npm run install-browsers
    npm run test || EXIT_CODE=1
    npm run check || EXIT_CODE=2
popd
echo -e "\e[0Ksection_end:`date +%s`:section_uitest_js\r\e[0K"

# Stop Django server
kill $DJANGO_PID || true

echo -e "\e[0Ksection_start:`date +%s`:section_uitest_py[collapsed=false]\r\e[0KRun Django LiveServerTestCase UI tests"
# Run Python playwright tests (uses Django LiveServerTestCase)
pushd playwright_pytests
    uv run coverage run --branch --source=. -m pytest --junitxml=../playwright-report.xml || EXIT_CODE=3
popd

echo -e "\e[0Ksection_end:`date +%s`:section_uitest_py\r\e[0K"

uv run coverage xml -o coverage-report.xml

exit $EXIT_CODE
