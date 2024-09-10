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


RUN --mount=type=ssh pip install --no-cache-dir -r requirements.txt
RUN rm requirements.txt

ARG VERSION_CHECK
RUN --mount=type=ssh git clone git@github.com:CZ-OPENSCREEN/elnx.git
ARG SCREENX_BRANCH=master
ARG SCREENX_TAG
WORKDIR /opt/screenx
RUN if [[ -n $SCREENX_TAG ]]; then git fetch origin --tags --prune && git checkout tags/$SCREENX_TAG; else if [[ $SCREENX_BRANCH != "master" ]]; then git checkout $SCREENX_BRANCH; fi; fi;

ARG DIR=elnx
WORKDIR /opt/screenx/${DIR}

COPY . .

# set configs
ARG SETTINGS_FILE=settings_local.py
RUN cp docker-cfg/${SETTINGS_FILE} ./settings_local.py
RUN cp /opt/screenx/docker-cfg/uwsgi.ini /opt/uwsgi.ini
ENV DJANGO_SETTINGS_MODULE=${DIR}.settings_local

# install frontened
WORKDIR /opt/screenx/${DIR}/frontend
RUN source ~/.bashrc && npm i
WORKDIR /opt/screenx
RUN --mount=type=ssh python manage.py link_frontend -d ${DIR}/frontend
RUN python manage.py link_static --no-links
WORKDIR /opt/screenx/${DIR}/frontend
RUN source ~/.bashrc && npm run build

# prepare user
WORKDIR /opt/screenx
RUN mkdir /opt/run
RUN useradd -D -s /bin/bash
RUN useradd -m screenx
RUN chown -R screenx.screenx /opt/screenx/
RUN chown -R screenx.screenx /opt/run
RUN chmod 700 ./docker-entrypoint.sh

# prepare static
RUN mkdir static
VOLUME /opt/screenx/static
RUN chown screenx.screenx /opt/screenx/static
USER screenx

RUN git log -1 --format="%at" | xargs -I{} date -d @{} +%Y%m%d-%H%M%S > VERSION
WORKDIR /opt/screenx/${DIR}
RUN git log -1 --format="%at" | xargs -I{} date -d @{} +%Y%m%d-%H%M%S > VERSION
WORKDIR /opt/screenx
RUN rm -rf frontend/
RUN rm -rf ${DIR}/frontend/
RUN rm -rf ./git ${DIR}/.git
USER root
RUN apt remove -yf gcc g++
RUN apt autoremove -yf
USER screenx
ARG DATABASE=postgres

VOLUME /opt/media
VOLUME /opt/screenx/ontologies

ENV UWSGI_PORT=9000
ENV UWSGI_PROCESSES=2
ENV UWSGI_THREADS=4
ENTRYPOINT ["/opt/screenx/docker-entrypoint.sh"]
CMD ["uwsgi", "--ini", "/opt/uwsgi.ini"]
