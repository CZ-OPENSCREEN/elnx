#!/usr/bin/env bash

set -euo pipefail

git ls-tree -r HEAD --name-only | grep '[.]sh$' | xargs shellcheck --shell=bash -e SC2002
