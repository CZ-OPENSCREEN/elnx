# syntax=docker/dockerfile:1
# FROM python:3.13-slim-trixie AS frontend
# RUN apt update && apt install -y nodejs npm
# WORKDIR /root/frontend
# COPY ./elnx/frontend/package*.json ./
# RUN npm i

FROM docker.io/python:3.13-slim-trixie AS build

# prerequisites
RUN apt update && apt install -y git openssh-client gcc g++ \
    imagemagick libmagic1 netcat-openbsd libldap2-dev libssl-dev libsasl2-dev \
    npm nodejs curl

RUN npm install -g npm@11

COPY --from=ghcr.io/astral-sh/uv:0.12.17@sha256:10787c682e4184e4f290de1171fd4703dc63de99221f10fe1c99002ce7fa9acc  /uv /uvx /bin/

# TODO: get rid of private dependencies
RUN mkdir -p -m 0700 ~/.ssh && ***REMOVED*** >> ~/.ssh/known_hosts

COPY . /opt/screenx

WORKDIR /opt/screenx

ENV UV_PROJECT_ENVIRONMENT=/usr/local
RUN --mount=type=ssh uv sync --no-dev --extra ldap --locked

ARG DIR=elnx


# set configs
ARG SETTINGS_FILE=docker-cfg/settings_local.py
ENV DJANGO_SETTINGS_MODULE=${DIR}.settings_local

# install frontend
# COPY --from=frontend /root/frontend/node_modules ${DIR}/frontend/node_modules
RUN --mount=type=ssh ls -lutra
# TODO: why do we need to npm install twice??
#       and how the hell does it work with "file:../../vue/sxhelpdesk..." deps?
# TODO: npm clean-install
RUN --mount=type=ssh cp ${SETTINGS_FILE} ./${DIR}/settings_local.py && \
    npm --prefix ./${DIR}/frontend i && \
    python manage.py link_frontend -d ${DIR}/frontend && \
    npm --prefix ./${DIR}/frontend i && \
    python manage.py link_static --no-links && \
    npm --prefix ./${DIR}/frontend run build && \
    rm -rf frontend ${DIR}/frontend && \
    git log -1 --format=%h > VERSION && \
    rm -rf ./git && \
    rm -rf ${DIR}/frontend/node_modules && \
    rm -rf ./*/vue


FROM docker.io/python:3.13-slim-trixie AS elnx

RUN apt update && apt install -y \
    libreoffice-writer libreoffice-calc libreoffice-impress libreoffice-core ffmpeg \
    imagemagick libmagic1 bubblewrap netcat-openbsd && apt-get clean -y

COPY --from=build /opt/screenx /opt/screenx
COPY --from=build /usr/local/lib/python3.13/site-packages /usr/local/lib/python3.13/site-packages
COPY --from=build /usr/local/bin /usr/local/bin

RUN ln -s /opt/screenx/docker-cfg/uwsgi.ini /opt/uwsgi.ini

# prepare user
WORKDIR /opt/screenx
ARG UID=1000
ARG GID=1001
RUN mkdir /opt/run && \
    groupadd -g ${GID} screenx && \
    useradd screenx -m -u ${UID} -g ${GID} -s /bin/bash && \
    usermod -aG screenx www-data && \
    mkdir -p static && \
    mkdir -p /opt/tmp && \
    mkdir -p /opt/media && \
    mkdir -p ontologies && \
    chown -R screenx.screenx /opt  && \
    chmod 700 /opt/screenx/docker-entrypoint.sh

VOLUME /opt/media
VOLUME /opt/screenx/ontologies
VOLUME /opt/tmp
VOLUME /opt/screenx/static
ARG DIR=elnx
ENV DJANGO_SETTINGS_MODULE=${DIR}.settings_local
ENV TMPDIR=/opt/tmp
USER screenx

ENV UWSGI_PORT=9000
ENV UWSGI_WORKERS=2
ENV UWSGI_THREADS=4
ENV BROKER_URL="redis://redis:6379/0"
ENV RESULT_BACKEND="redis://redis:6379/0"
ENTRYPOINT ["/opt/screenx/docker-entrypoint.sh"]
CMD ["uwsgi", "--ini", "/opt/uwsgi.ini"]
