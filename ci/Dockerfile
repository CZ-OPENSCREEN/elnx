FROM docker.io/python:3.12-trixie

RUN apt-get update && apt-get install -y --no-install-recommends \
    openbabel \
    imagemagick \
    npm nodejs \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*


