FROM nginx:stable-alpine

RUN rm /etc/nginx/conf.d/default.conf
RUN mkdir /etc/nginx/templates
ENV UWSGI_PORT=9000
COPY screenx.conf.template /etc/nginx/templates
VOLUME /mnt/static