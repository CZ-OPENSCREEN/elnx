#!/usr/bin/env bash

set -euo pipefail
echo -e "\e[0Ksection_start:$(date +%s):section_pip_install[collapsed=true]\r\e[0Kuv sync --locked"

    uv sync --locked --all-extras

echo -e "\e[0Ksection_end:$(date +%s):section_pip_install\r\e[0K"


echo -e "\e[0Ksection_end:$(date +%s):section_git_install\r\e[0K"
