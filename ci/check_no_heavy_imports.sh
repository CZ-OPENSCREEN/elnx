#!/usr/bin/env bash

# Ensure `manage.py --help` does not eagerly import heavy scientific modules.
# This unnecessarily slows down local development

set -euo pipefail

# export DJANGO_SETTINGS_MODULE=ci.settings_local_ci
# export DJANGO_SETTINGS_MODULE=ci.settings_local_ci

# Heavy modules that must stay lazy. Extend this list as more modules are
# converted to lazy imports. (pandas is intentionally excluded for now: it is
# still imported eagerly in several modules.)
TRACE_FILE=$(mktemp)
trap 'rm -f "$TRACE_FILE"' EXIT

if ! time uv run python -X importtime manage.py --help 1>/dev/null 2>"$TRACE_FILE"; then
    echo "ERROR: 'manage.py --help' fails."
    uv run python manage.py --help
    exit 1
fi


if cat "$TRACE_FILE" | grep -E '\|\s+(scipy|sklearn|matplotlib|openbabel|networkx|statsmodels|wand|openai|httpx|synergy|torch|tensorflow)$'; then
    echo "ERROR: forbidden modules imported during 'manage.py --help'."
    echo "These heavy modules must be imported lazily (inside the function that uses them), not at module top level."
    echo "See existing lazy imports for examples."
    echo "If it's hard to avoid it, you can remove if from the blacklist, this is just to keep dev startup times reasonable"
    exit 1
fi

echo "OK: 'manage.py --help' does not import any forbidden heavy modules:"
