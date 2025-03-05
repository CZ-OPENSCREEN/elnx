FROM nginx:stable-alpine

ARG GID=1001
ARG UID=1000
RUN rm /etc/nginx/conf.d/default.conf && \
    mkdir /etc/nginx/templates && \
    mkdir -p /mnt/static && chown ${UID}:${GID} /mnt/static && \
    mkdir -p /mnt/tmp && chown ${UID}:${GID} /mnt/tmp && \
    mkdir -p /mnt/media && chown ${UID}:${GID} /mnt/media

RUN addgroup -g ${GID} screenx
RUN addgroup nginx screenx

ENV UWSGI_PORT=9000
COPY screenx.conf.template /etc/nginx/templates
VOLUME /mnt/static
VOLUME /mnt/tmp
VOLUME /mnt/media
