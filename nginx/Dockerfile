FROM nginx:stable-alpine

RUN rm /etc/nginx/conf.d/default.conf
ARG CFG=screenx.conf
COPY $CFG /etc/nginx/conf.d
VOLUME /mnt/static