# syntax=docker/dockerfile:1
FROM python:3.12.4-slim-bullseye AS base

SHELL ["/bin/bash", "-c"]
RUN apt update

# prerequisites
RUN apt install -y git openssh-client gcc g++ curl \
    libreoffice-writer libreoffice-calc libreoffice-impress libreoffice-core ffmpeg \
    imagemagick libmagic1 supervisor nginx libldap2-dev libssl-dev libsasl2-dev

# node
WORKDIR /opt
ENV NVM_NODEJS_ORG_MIRROR=http://nodejs.org/dist
ENV REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt
ENV CURL_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt
RUN curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.7/install.sh | bash
RUN source ~/.bashrc && nvm install 16


FROM base AS elnx
COPY ./requirements.txt ./requirements.txt
RUN pip install --no-cache-dir rdkit uwsgi
RUN mkdir -p -m 0700 ~/.ssh && ***REMOVED*** >> ~/.ssh/known_hosts


RUN --mount=type=ssh pip install --no-cache-dir -r requirements.txt
RUN rm requirements.txt

RUN --mount=type=ssh git clone git@github.com:CZ-OPENSCREEN/elnx.git elnx
ARG SCREENX_BRANCH=master
ARG SCREENX_TAG
WORKDIR /opt/elnx/elnx
RUN if [[ -n $SCREENX_TAG ]]; then git fetch origin --tags --prune && git checkout tags/$SCREENX_TAG; else if [[ $SCREENX_BRANCH != "master" ]]; then git checkout $SCREENX_BRANCH; fi; fi;

COPY . .


ARG CFG_DIR=docker-cfg
# # set configs
RUN cp ./${CFG_DIR}/settings_local.py ./settings_local.py
RUN ln -s /opt/elnx/elnx/${CFG_DIR}/elnx-uwsgi.ini /opt/elnx-uwsgi.ini
ENV DJANGO_SETTINGS_MODULE=elnx.settings_local
RUN ln -s /opt/elnx/elnx/${CFG_DIR}/supervisor.conf /etc/supervisor/conf.d/supervisor.conf
RUN ln -s /opt/elnx/elnx/${CFG_DIR}/elnx-nginx.conf /etc/nginx/sites-enabled/elnx.conf

# install frontened
WORKDIR /opt/elnx/elnx/frontend
RUN source ~/.bashrc && npm i
WORKDIR /opt/elnx
RUN --mount=type=ssh python manage.py link_frontend -d elnx/frontend
WORKDIR /opt/elnx/elnx/frontend
RUN source ~/.bashrc && npm run build

# make links and variables
WORKDIR /opt/elnx

RUN python manage.py link_static

RUN unlink /etc/nginx/sites-enabled/default
RUN echo "daemon off;" >> /etc/nginx/nginx.conf

RUN mkdir /opt/run
EXPOSE 80

RUN rm -rf frontend/
RUN rm -rf elnx/frontend/
RUN rm -rf ./git
RUN apt remove -yf gcc g++
RUN apt autoremove -yf

RUN useradd -D -s /bin/bash
RUN useradd -m elnx
ENV HOME=/home/elnx
RUN chown -R elnx.elnx /opt/elnx/
RUN chown -R elnx.elnx /opt/run
RUN usermod -aG elnx www-data
RUN chmod 700 ./elnx/docker-run.sh
VOLUME /opt/log
VOLUME /opt/media
CMD ./elnx/docker-run.sh
