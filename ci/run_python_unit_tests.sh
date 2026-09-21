#!/usr/bin/env bash

set -euo pipefail

test_results_url="$CI_PIPELINE_URL/test_report?job_name=$CI_JOB_NAME_SLUG"

echo -e "\e[0Ksection_start:$(date +%s):section_py_unit_test[collapsed=true]\r\e[0KRunning backend unit tests"
echo "Results: $test_results_url"

EXIT_CODE=0

# TODO: wait for startup?
connection_attempt=0
while ! psql -h host.containers.internal -p 5432 -U postgres -c "select 1" &> /dev/null; do
    sleep 0.1
    connection_attempt=$((connection_attempt+1))
    if (( connection_attempt > 600 )); then
        echo -e "\e[0Ksection_end:$(date +%s):section_py_unit_test\r\e[0K"
        echo -e "\e[31mCould not connect to postgres server in time\e[0m"
        exit 1
    fi
done

echo "PostgreSQL server is up, running tests"

export DJANGO_SETTINGS_MODULE=ci.settings_local_ci

uv run coverage run --branch --source=. -m pytest --junitxml=pytest-report.xml || EXIT_CODE=2

echo "Exporting unit test code coverage"
uv run coverage xml -o coverage-report.xml

echo -e "\e[0Ksection_end:$(date +%s):section_py_unit_test\r\e[0K"

if test "$EXIT_CODE" != "0"; then
    echo -e "\e[31mBackend unit tests failed: expand logs above for details or see the GitLab test report\e[0m"
fi

exit "$EXIT_CODE"

