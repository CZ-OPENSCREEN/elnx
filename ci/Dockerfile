FROM docker.io/python:3.12-trixie

RUN apt-get update && apt-get install -y --no-install-recommends \
    openbabel \
    imagemagick libmagic1 \
    npm nodejs \
    postgresql-client \
    jq \
    shellcheck \
    git \
    && apt clean -y \
    && rm -rf /var/lib/apt/lists/* \
    && npm install -g npm@11.18.0 \
    && pip install uv


