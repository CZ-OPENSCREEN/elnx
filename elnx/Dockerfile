# syntax=docker/dockerfile:1
FROM python:3.12.4-slim-bullseye AS frontend
SHELL ["/bin/bash", "-c"]
RUN apt update && apt install -y curl
ENV NVM_NODEJS_ORG_MIRROR=http://nodejs.org/dist
RUN curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.7/install.sh | bash && \
    source ~/.bashrc && nvm install 16 && \
    mkdir /root/frontend
WORKDIR /root/frontend
COPY ./frontend/package*.json ./
RUN source ~/.bashrc && npm i

FROM python:3.12.4-slim-bullseye AS build

SHELL ["/bin/bash", "-c"]

# prerequisites
RUN apt update && apt install -y git openssh-client gcc g++ \
    imagemagick libmagic1 netcat libldap2-dev libssl-dev libsasl2-dev

WORKDIR /opt
COPY ./requirements*.txt ./
RUN mkdir -p -m 0700 ~/.ssh && ***REMOVED*** >> ~/.ssh/known_hosts


RUN --mount=type=ssh pip install --no-cache-dir uwsgi && \
    find . -name "requirements*.txt" -exec pip install --no-cache-dir -r {} \;
RUN rm requirements*.txt

ARG VERSION_CHECK
RUN --mount=type=ssh git clone git@github.com:CZ-OPENSCREEN/elnx.git
ARG SCREENX_BRANCH=master
ARG SCREENX_TAG
WORKDIR /opt/screenx
RUN --mount=type=ssh if [[ -n $SCREENX_TAG ]]; then git fetch origin --tags --prune && git checkout tags/$SCREENX_TAG; else if [[ $SCREENX_BRANCH != "master" ]]; then git checkout $SCREENX_BRANCH; fi; fi;

ARG DIR=elnx

COPY . ${DIR}

# set configs
ARG SETTINGS_FILE=docker-cfg/settings_local.py
ENV DJANGO_SETTINGS_MODULE=${DIR}.settings_local

# install frontend
COPY --from=frontend /root/.bashrc /root/.bashrc
COPY --from=frontend /root/.npm /root/.npm
COPY --from=frontend /root/.nvm /root/.nvm
COPY --from=frontend /root/frontend/node_modules ${DIR}/frontend/node_modules
RUN --mount=type=ssh cp ${SETTINGS_FILE} ./${DIR}/settings_local.py && \
    source ~/.bashrc && \
    python manage.py link_frontend -d ${DIR}/frontend && \
    npm --prefix ./${DIR}/frontend i && \
    python manage.py link_static --no-links && \
    npm --prefix ./${DIR}/frontend run build && \
    rm -rf frontend ${DIR}/frontend && \
    git log -1 --format=%h > VERSION && \
    git -C ${DIR} log -1 --format=%h > ${DIR}/VERSION && \
    rm -rf ./git ${DIR}/.git


FROM python:3.12.4-slim-bullseye AS elnx

RUN apt update && apt install -y \
    libreoffice-writer libreoffice-calc libreoffice-impress libreoffice-core ffmpeg \
    imagemagick libmagic1 bubblewrap netcat && apt-get clean -y

COPY --from=build /opt/screenx /opt/screenx
COPY --from=build /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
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
