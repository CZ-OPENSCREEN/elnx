#!/usr/bin/env bash
set -euo pipefail

cd "$1"

if ! npm ci; then
    npm ci --verbose || true
    npm install
    git diff
    echo "npm ci failed in '$1', please adjust the lockfile as per diff above"
    exit 1
fi

