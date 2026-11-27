# ELNX installation

## Prerequisites

For full-containerized run only **Docker** and **Docker compose** is needed.
Alternatively, (rootless) Podman (with Docker compose) is also supported.

However you may wish to run some services outside Docker, that may include
- PostgreSQL database (main database system)
- Valkey or any Redis-compatible database (secondary non-persistent database for Celery task broker and results, in future may be used for user sessions)
- uWsgi aplication server
- Celery task server
- Nginx HTTPS server and / or reverse proxy

## Containerized setup

1. Clone ELNX repo `git clone https://github.com/CZ-OPENSCREEN/elnx.git`
1. Create the environment file and edit it according to your configuration:
   ```bash
   cd elnx/elnx/docker-compose
   cp .env.sample  .env
   ```
1. Change Django secret and database passwords:
   ```bash
   perl -pi -e 's/TODOrandom/do { chomp(my $x = qx(openssl rand -base64 39)); $x }/ge' .env
   ```
1. Edit `.env` to configure your instance:
   * Include your domain name in `ALLOWED_HOSTS`
   * Set `NGINX_PORT` to a free port on your host
   * **(optional)** Configure outgoing mail server.
   * If using Podman, uncomment the `COMPOSE_FILE` line
1. **(optional)** Create `settings_local.py` via `cp settings_local.py.sample settings_local.py` and mount it into the web and worker containers. Only required for configuring LDAP or changing more advanced settings.
1. **(optional)** If you are running multiple instances on one machine, change the `name: elnx` in the compose or compose.override.yml file.
1. Run `docker compose up`
1. Login credentials of the first administrator account are printed in the `elnx` container logs.
    - Log in at `http://localhost:8000`

Call management commands with:

```bash
docker compose exec web ./manage.py [command]
```

For example, `docker compose exec web ./manage.py createsuperuser` to create an additional superuser.


## Configuration in `settings.py`

Here are some settings option you might want to use in your local `setting_local.py` module. For a complete list of configuration options see `settings_local.py.sample`.

```python
# Puts whole app in Debug mode: instead of alerting admins for some errors like HTTP 500 or 404 you'll see a debug page with all available information.
# Never use this in production environment, even though the most sensitive parameters are hidden, it is wildly insecure
# (i.e. anyone can reset any user's password if the mailserver fails: the message containing the reset token is not censored)
DEBUG = False

# Mandatory security feature - all the hosts that ELNX is available at must be listed here or en error will be raised
ALLOWED_HOSTS = ["elnx.cz"]

# used for cryptographic signing, keep secret in production
SECRET_KEY = "someRandomSecretString"

# email settings
EMAIL_HOST = 'elnx.cz'
EMAIL_PORT = 25
EMAIL_HOST_USER = "elnx@elnx.cz"
EMAIL_HOST_PASSWORD = None
EMAIL_USE_TLS = False
EMAIL_USE_SSL = False
DEFAULT_FROM_EMAIL = "admin@elnx.cz"

# URL leading to DOCs
DOCS_URL = "https://docs.elnx.cz/"
# URL leading to user support
SUPPORT_URL = "https://support.elnx.cz"

# Enable / disable the option to reset password (LDAP accounts canot be reset either way)
LOGIN_PASSWORD_RESET = True

# Text that shows above login form
LOGIN_LABEL = "Insert your enterprise credentials"

# Mandatory if HTTPS is handled by proxy
# see: https://docs.djangoproject.com/en/5.2/ref/settings/#secure-proxy-ssl-header
# also the header and value must be passed / provided by web server
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# list of admins that will be alerted in case of server error
ADMINS = (
    ('Admin 1', 'admin1@elnx.cz'),
    ('Admin 2', 'admin2@elnx.cz'),
)

# superusers will get Django debug page on exceptions
ALLOW_ADMIN_DEBUG_ERRORS = True

# shows in HTML title and in some E-mail templates
SITE_TITLE = "ELNX"

# path to media files, for Docker deployment the value should not change
MEDIA_ROOT = "/opt/media"
```

ELNX is written in Django, so you can set [any Django setting](https://docs.djangoproject.com/en/5.2/ref/settings/).
LDAP authentication is implemented using [django-auth-ldap package](https://django-auth-ldap.readthedocs.io/en/latest/), which is also configured in `settings.py`.


## Build and run from source code

Docker-compose can also be instructed to rebuild the container instead of pulling a pre-built version from the registry.

```
git clone https://github.com/CZ-OPENSCREEN/elnx.git
cd elnx/elnx/docker-compose
ELNX_PULL_POLICY=build docker compose up --build
```

Then follow guide on _Containerized setup_ above.

For development and debugging, we recommend running ELNX outside the container (as container build is slow).
See the [./CONTRIBUTING.md] guide on how to run ELNX locally.

## Nginx reverse proxy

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

```
docker compose pull
```

## Troubleshooting

<details>
<summary>Expand troubleshooting</summary>

* **Providing system SSL Certificates**
   - If SSL certificates need to be provided from host to containers, please specify following env vars with paths to mounted certificates (i.e. /etc/ssl/certs/ca-bundle.crt) to `web` and `celery` containers:
     `LDAPTLS_CACERT`, `REQUESTS_CA_BUNDLE`, `SSL_CERT_FILE`, `CURL_CA_BUNDLE`

</details>
