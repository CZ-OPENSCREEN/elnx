FROM docker.io/python:3.12-trixie

RUN apt-get update && apt-get install -y --no-install-recommends \
    openbabel \
    imagemagick libmagic1 \
    npm nodejs \
    postgresql-client \
    jq \
    && apt clean -y \
    && rm -rf /var/lib/apt/lists/* \
    && npm install -g npm \
    && pip install uv

RUN pip install playwright && \
    playwright install-deps && \
    NODE_TLS_REJECT_UNAUTHORIZED=0 playwright install chromium firefox webkit


