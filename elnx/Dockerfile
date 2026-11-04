FROM docker.io/python:3.14-slim-trixie AS build

# build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    git openssh-client gcc g++ \
    imagemagick libmagic1 netcat-openbsd libldap2-dev libssl-dev libsasl2-dev \
    npm nodejs curl

RUN npm install -g npm@11

COPY --from=ghcr.io/astral-sh/uv:0.13.5@sha256:a12ede1e6dc90d3b3e600d0901731e71f0ab0f4d72683ea097b76c19c43cc8df /uv /uvx /bin/

# TODO: get rid of private dependencies
RUN mkdir -p -m 0700 ~/.ssh && ***REMOVED*** >> ~/.ssh/known_hosts

COPY pyproject.toml uv.lock /opt/screenx

WORKDIR /opt/screenx

ENV UV_PROJECT_ENVIRONMENT=/usr/local
RUN --mount=type=ssh uv sync --no-dev --extra ldap --locked

ARG DIR=elnx

COPY . /opt/screenx

# set configs
ARG SETTINGS_FILE=docker-cfg/settings_local.py
ENV DJANGO_SETTINGS_MODULE=${DIR}.settings_local

# install frontend
RUN --mount=type=ssh cp ${SETTINGS_FILE} ./${DIR}/settings_local.py && \
    python manage.py link_frontend -d ${DIR}/frontend && \
    npm --prefix ./${DIR}/frontend clean-install && \
    python manage.py link_static --no-links && \
    npm --prefix ./${DIR}/frontend run build && \
    git log -1 --format=%h > VERSION && \
    rm -rf ./.git ./.gitignore ./pytest.ini ./*/frontend ./*/vue ./screenx/*/vue ./*/tests ./*/fixtures


FROM docker.io/python:3.14-slim-trixie AS elnx

# runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libreoffice-writer libreoffice-calc libreoffice-impress libreoffice-core ffmpeg \
    imagemagick libmagic1 bubblewrap netcat-openbsd \
    fonts-liberation fonts-crosextra-caladea fonts-crosextra-carlito fonts-opensymbol fonts-noto-core \
    # headless LibreOffice never uses the GL stack; this drops Mesa's software renderer (libgl1-mesa-dri) and its ~124 MiB libLLVM.so.19.1
    && apt-get purge -y --auto-remove libgl1-mesa-dri libllvm19 \
    && apt-get clean -y && rm -rf /var/lib/apt/lists/*

COPY --from=build /opt/screenx /opt/screenx
COPY --from=build /usr/local/lib/python3.14/site-packages /usr/local/lib/python3.14/site-packages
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
    chown -R screenx:screenx /opt  && \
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
