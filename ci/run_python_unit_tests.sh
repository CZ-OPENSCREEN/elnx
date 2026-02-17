#!/usr/bin/env bash

set -e
set -x

# TODO: wait for startup?
psql -h host.containers.internal -p 5432 -U postgres -c "select 1"

export DJANGO_SETTINGS_MODULE=ci.settings_local_ci

$VENV_PATH/bin/coverage run --branch --source=. -m pytest --junitxml=pytest-report.xml

$VENV_PATH/bin/coverage xml -o coverage-report.xml


