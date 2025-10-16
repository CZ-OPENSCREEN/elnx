# ELNX installation

## Prerequisites

For full-conteinerized run only a **Docker** and **Docker compose** is needed. However you may wish to run some services outside Docker, that may include
- PostgreSQL database (main database system)
- Redis database (secondary non-persistent database for task broker and results, in future maybe for user sessions)
- uWsgi aplication server
- Celery task server
- Nginx HTTPS server and / or reverse proxy

## Preparation

1. Clone ELNX repo `git clone git@github.com:CZ-OPENSCREEN/elnx.git`
2. If you want to add additional modules, input its (pip) list in file named `requirements_[*].txt` (replace the `[*]` with whatever makes sense to you) inside the cloned repository. Modules containing also GUI part must appear in `EXTRA_APPS` env var (see further)
3. Dockerfile and basic docker-compose are already present in elnx, so only docker-compose with adujsted settings need to be provided, and django settings module (for very basic configuration even the default settings.py can be retained):
    1. Create a directory for docker configs somewhere outside repository (recomended) or use directly this repo (mostly just for proof-of-concept case) and `cd` in that dir
    2. Create Env file for docker compose `.env` (`cp /path-to-repository/.env.smple .env`) and chanage variable values according to your instance. Make sure to add extra modules with frontend in `EXTRA_APPS` variable:
    ```bash
    SCREENX_TAG=v2.3.0
    EXTRA_APPS="my_app"
    ```
    3. Create `docker-compose.yml` file that includes basic docker config and override
      ```yaml
      name: elnx

      include:
        - path:
          - /path-to-repository/docker-compose/docker-db.yml
        - path:
          - /path-to-repository/docker-compose/docker-webapp.yml
          - ./override.yml

      ```
    4. Create django settings module `settings_local.py` (initial sample may be sourced from `cp /path-to-repository/docker-cfg/settings_local.py settings_local.py`) that will be later mounted into containers. Keep an eye on couple of important settings, that refer to internal docker container path:
      ```python
      MEDIA_ROOT = "/opt/media"
      CELERY_BEAT_SCHEDULE_FILENAME = "/opt/tmp/celerybeat-schedule"
      CELERY_BROKER_URL = "redis://redis:6379/0"
      CELERY_RESULT_BACKEND = 'redis://redis:6379/0'

      ```
      If you HTTPS is handled by proxy, add
      ```python
      SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
      ```
    5. Create override file(s) that will change what is needed; in this example just expose port 80 tohost as 8000 and mount settings file where needed:
      `override.yml`
      ```yaml
      services:
        nginx:
          ports:   
            - 8000:80

        web:
          volumes:
            - ${PWD}/settings_local.py:/opt/screenx/elnx/settings_local.py

        celery:
          volumes:
            - ${PWD}/settings_local.py:/opt/screenx/elnx/settings_local.py

        celery-beat:
          volumes:
            - ${PWD}/settings_local.py:/opt/screenx/elnx/settings_local.py
      ```
      Check SSH option, by default it's set to use current user's id_rsa credentials, see [here](https://docs.docker.com/reference/compose-file/build/#ssh)

## Build & run
 Build and run simply with command
 ```bash
 docker compose up -d --build
 ```
 either in inside dir with docker config or use add `-f /path-to/docker-compose.yml` argument after `compose`.
 Call management commands with
 ```bash
 docker compose exec web manage.py [command]
 ```

Setup Nginx only to pass the request to container.

```conf
{
  ...
  location / {
      proxy_set_header Host $host;
      proxy_pass http://127.0.0.1:8000;
      include uwsgi_params;
      # add this line if HTTPS is handled by proxy
      proxy_set_header X-Forwarded-Proto https;
  }

}
```

## Update

1. git pull elnx repository
2. update SCREENX_TAG value in `.env` file
3. re-run `docker compose up -d --build` command