FROM nginx:stable-alpine

RUN rm /etc/nginx/conf.d/default.conf && \
    mkdir /etc/nginx/templates && \
    mkdir -p /mnt/static  && \
    chown nginx.nginx /mnt/static && \
    mkdir -p /mnt/tmp && \
    chown nginx.nginx /mnt/tmp && \
    mkdir -p /mnt/media && \
    chown nginx.nginx /mnt/media

ARG GID=1001
RUN addgroup -g ${GID} screenx
RUN addgroup nginx screenx

ENV UWSGI_PORT=9000
COPY screenx.conf.template /etc/nginx/templates
VOLUME /mnt/static
VOLUME /mnt/tmp
VOLUME /mnt/media