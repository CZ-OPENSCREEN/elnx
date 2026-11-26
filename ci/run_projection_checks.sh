#!/usr/bin/env bash

set -euo pipefail

# Check that the public ELNX projection is self-sufficient:
# ruff, pyrefly and the unit tests must pass in the projected repository.

orig="$(pwd)"

echo -e "\e[0Ksection_start:$(date +%s):section_projection[collapsed=true]\r\e[0KCreating public ELNX projection"
# CI checks out a detached HEAD, but the projection script needs a named branch
git checkout -B "$CI_COMMIT_BRANCH" "origin/$CI_COMMIT_BRANCH"
bash ci/public-projection.sh /tmp/screenx-public
echo -e "\e[0Ksection_end:$(date +%s):section_projection\r\e[0K"

cd /tmp/screenx-public/screenx

uv sync --extra ldap  # don't include chem, ELNX must work without

uv run ruff check --output-format=full --color=always
uv run pyrefly check --min-severity error --output-format full-text

ci/run_shellcheck.sh

echo -e "\e[0Ksection_start:$(date +%s):section_projection_unit_tests[collapsed=true]\r\e[0KUnit tests in the projection"

DJANGO_SETTINGS_MODULE=ci.settings_local_ci \
    uv run -m pytest "--junitxml=$orig/elnx-pytest-report.xml"

echo -e "\e[0Ksection_end:$(date +%s):section_projection_unit_tests\r\e[0K"
