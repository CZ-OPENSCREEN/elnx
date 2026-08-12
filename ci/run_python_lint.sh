#!/usr/bin/env bash

set -euo pipefail

EXIT_CODE=0

uv run ruff check --output-format=gitlab --output-file=ruff-code-quality-report.json || EXIT_CODE=1
# readable log output
uv run ruff check --output-format=full --color=always || true

exit "$EXIT_CODE"
