FROM nginx:stable-alpine

RUN rm /etc/nginx/conf.d/default.conf && \
    mkdir /etc/nginx/templates && \
    if [[ ! -d "/mnt/static" ]]; then mkdir /mnt/static; fi && \
    chown nginx.nginx /mnt/static && \
    if [[ ! -d "/mnt/tmp" ]]; then mkdir /mnt/tmp; fi && \
    chown nginx.nginx /mnt/tmp && \
    if [[ ! -d "/mnt/media" ]]; then mkdir /mnt/media; fi && \
    chown nginx.nginx /mnt/media

RUN addgroup -g 1000 dummy1
RUN addgroup -g 1001 dummy2
RUN addgroup nginx dummy1
RUN addgroup nginx dummy2

ENV UWSGI_PORT=9000
COPY screenx.conf.template /etc/nginx/templates
VOLUME /mnt/static
VOLUME /mnt/tmp
VOLUME /mnt/media