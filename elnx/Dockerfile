# syntax=docker/dockerfile:1
FROM python:3.12.4-slim-bullseye AS base

SHELL ["/bin/bash", "-c"]
RUN apt update

# prerequisites
RUN apt install -y git openssh-client gcc g++ curl \
    libreoffice-writer libreoffice-calc libreoffice-impress libreoffice-core ffmpeg \
    imagemagick libmagic1 netcat libldap2-dev libssl-dev libsasl2-dev

# node
WORKDIR /opt
ENV NVM_NODEJS_ORG_MIRROR=http://nodejs.org/dist
ENV REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt
ENV CURL_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt
RUN curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.7/install.sh | bash
RUN source ~/.bashrc && nvm install 16


FROM base AS elnx
COPY ./requirements.txt ./requirements.txt
RUN pip install --no-cache-dir uwsgi
RUN mkdir -p -m 0700 ~/.ssh && ***REMOVED*** >> ~/.ssh/known_hosts


RUN --mount=type=ssh pip install --no-cache-dir -r requirements.txt && \
    if [[ -f requirements_extra.txt ]]; then pip install --no-cache-dir -r requirements_extra.txt; fi
RUN rm requirements.txt

ARG VERSION_CHECK
RUN --mount=type=ssh git clone git@github.com:CZ-OPENSCREEN/elnx.git
ARG SCREENX_BRANCH=master
ARG SCREENX_TAG
WORKDIR /opt/screenx
RUN --mount=type=ssh if [[ -n $SCREENX_TAG ]]; then git fetch origin --tags --prune && git checkout tags/$SCREENX_TAG; else if [[ $SCREENX_BRANCH != "master" ]]; then git checkout $SCREENX_BRANCH; fi; fi;

ARG DIR=elnx
# WORKDIR /opt/screenx/${DIR}

COPY . ${DIR}

# set configs
ARG SETTINGS_FILE=docker-cfg/settings_local.py
ENV DJANGO_SETTINGS_MODULE=${DIR}.settings_local
RUN cp ${SETTINGS_FILE} ./${DIR}/settings_local.py && \
    cp ./docker-cfg/uwsgi.ini /opt/uwsgi.ini

# install frontened
# WORKDIR /opt/screenx/${DIR}/frontend
RUN source ~/.bashrc && npm --prefix ./${DIR}/frontend i
# WORKDIR /opt/screenx
RUN --mount=type=ssh python manage.py link_frontend -d ${DIR}/frontend
RUN source ~/.bashrc && \
    python manage.py link_static --no-links && \
    npm --prefix ./${DIR}/frontend run build && \
    rm -rf ${DIR}/frontend && \
    rm -rf frontend
# WORKDIR /opt/screenx/${DIR}/frontend
# RUN source ~/.bashrc && npm run build && rm -rf node_modules

# prepare user
WORKDIR /opt/screenx
RUN mkdir /opt/run && \
    useradd -D -s /bin/bash && \
    useradd -m screenx && \
    chown -R screenx.screenx /opt/run && \
    chmod 700 ./docker-entrypoint.sh && \
    if [[ ! -d static ]]; then mkdir static; fi && \
    chown screenx.screenx /opt/screenx/static && \
    if [[ ! -d /opt/tmp ]]; then mkdir /opt/tmp; fi && \
    chown screenx.screenx /opt/tmp && \
    if [[ ! -d /opt/media ]]; then mkdir /opt/media; fi && \
    chown screenx.screenx /opt/media && \
    if [[ ! -d ontologies ]]; then mkdir ontologies; fi && \
    chown screenx.screenx ontologies && \
    git log -1 --format=%h > VERSION && \
    git -C ${DIR} log -1 --format=%h > ${DIR}/VERSION && \
    rm -rf ./git ${DIR}/.git && \
    chown -R screenx.screenx /opt/screenx && \
    apt remove -yf gcc g++ && \
    apt autoremove -yf

ARG DATABASE=postgres

VOLUME /opt/screenx/static
VOLUME /opt/media
VOLUME /opt/screenx/ontologies
VOLUME /opt/tmp

USER screenx
ENV UWSGI_PORT=9000
ENV UWSGI_WORKERS=2
ENV UWSGI_THREADS=4
ENV BROKER_URL="redis://redis:6379/0"
ENV RESULT_BACKEND="redis://redis:6379/0"
ENTRYPOINT ["/opt/screenx/docker-entrypoint.sh"]
CMD ["uwsgi", "--ini", "/opt/uwsgi.ini"]
