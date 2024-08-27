FROM nginx:stable-alpine

RUN rm /etc/nginx/conf.d/default.conf
ARG CFG=nginx.conf
COPY $CFG /etc/nginx/conf.d
VOLUME /mnt/static