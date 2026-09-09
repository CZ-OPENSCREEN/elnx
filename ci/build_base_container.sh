#!/usr/bin/env bash

name=$1
dockerfile=$2
cache_path=$3

set -euo pipefail

if [ -f "$cache_path" ]; then
    echo -e "\e[0Ksection_start:$(date +%s):section_base_docker_build[collapsed=true]\r\e[0KLoading cached Docker image '$name'"
    cat "$cache_path" | zstd --decompress --long=31 | podman load
    echo -e "\e[0Ksection_end:$(date +%s):section_base_docker_build\r\e[0K"
else
    set -x
    mkdir -p "$(dirname "$cache_path")"
    echo -e "\e[0Ksection_start:$(date +%s):section_base_docker_build[collapsed=true]\r\e[0KBuilding Docker image '$name'"
    podman build -t "$name:latest" -f "$dockerfile" .
    echo "docker build done"
    podman save "$name:latest" | zstd --long=30 -8 > "$cache_path"
    ls -la "$(dirname "$cache_path")"
    echo -e "\e[0Ksection_end:$(date +%s):section_base_docker_build\r\e[0K"
fi

