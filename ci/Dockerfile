FROM docker.io/python:3.14-trixie

RUN sed -i 's|http://|https://|g' /etc/apt/sources.list.d/debian.sources

RUN apt-get update && apt-get install -y --no-install-recommends \
    openbabel \
    imagemagick libmagic1 \
    bubblewrap \
    npm nodejs \
    postgresql-client \
    jq \
    shellcheck \
    git \
    libsasl2-dev \
    git-filter-repo \
    && apt clean -y \
    && rm -rf /var/lib/apt/lists/* \
    && npm install -g npm@11.18.0 \
    && pip install uv


