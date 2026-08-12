#!/usr/bin/env bash

set -euo pipefail
set -x

test_results_url="$CI_PIPELINE_URL/test_report?job_name=$CI_JOB_NAME_SLUG"

echo -e "\e[0Ksection_start:$(date +%s):section_py_unit_test[collapsed=true]\r\e[0KRunning backend unit tests"
echo "Results: $test_results_url"

# TODO: wait for startup?
psql -h host.containers.internal -p 5432 -U postgres -c "select 1"

export DJANGO_SETTINGS_MODULE=ci.settings_local_ci

uv run coverage run --branch --source=. -m pytest --junitxml=pytest-report.xml

uv run coverage xml -o coverage-report.xml

echo -e "\e[0Ksection_end:$(date +%s):section_py_unit_test\r\e[0K"

