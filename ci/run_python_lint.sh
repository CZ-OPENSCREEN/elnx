#!/usr/bin/env bash

set -euo pipefail

EXIT_CODE=0

uv run ruff check --output-format=gitlab --output-file=ruff-code-quality-report.json || EXIT_CODE=1
# readable log output
uv run ruff check --output-format=full --color=always || true


# run pyrefly in two different settings:
#  * enforced rules (very narrow for now)
#  * all rules for the "code quality decreased GitLab thing"

uv run pyrefly check \
    --ignore missing-attribute,bad-index,bad-argument-type,unsupported-operation,bad-override,bad-assignment,no-matching-overload,not-iterable,unbound-name \
    --output-format full-text || true # || EXIT_CODE="$((EXIT_CODE + 2))"

uv run pyrefly check \
    --output-format code-climate --output pyrefly-code-quality-report.json \
    --min-severity warn || true

jq -s 'add' ./*-code-quality-report.json > merged-code-quality-report.json

exit "$EXIT_CODE"
