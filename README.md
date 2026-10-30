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
1. Create the environment file and edit it according to your configuration:
   `cp docker-compose/.env.sample docker-compose/.env`
1. Change Django secret and database passwords:
   `perl -pi -e 's/TODOrandom/do { chomp(my $x = qx(openssl rand -hex 16)); $x }/ge' docker-compose/.env`
1. (optional) create `settings_local.py` via `cp settings_local.py.sample settings_local.py` (or use the default settings for simple configurations)

### SSL Certificates
If SSL certificates need to be provided from host to containers, please specify following env vars with corresponding paths to cretificates using either secets of mounts to `web` and `celery` containers:
 - LDAPTLS_CACERT
 - REQUESTS_CA_BUNDLE
 - SSL_CERT_FILE
 - CURL_CA_BUNDLE


### Configuration

Here are some settings option you might want to use in your local `setting_local.py` module. For a complete list of configuration options see `settings_local.py.sample`.

```python
# Puts whole app in Debug mode: instead of alerting admins for some errors like HTTP 500 or 404 you'll see a debug page with all available information.
# Never use this in production environment, even though the most sensitive paramteres are hidden, also causes some lesser memory leaks.
DEBUG = True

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

# shows in HTML title and in some E-mail templates
SITE_TITLE = "ELNX"

# path to media files, for Docker deployment the value should not change
MEDIA_ROOT = "/opt/media"
```


## Build & run
 All compose commands must be run from the `docker-compose` directory (where the `.env` file lives):
 ```bash
 cd docker-compose
 docker compose up -d --build
 ```
 For local customizations create `docker-compose/docker-compose.override.yml`.
 It is merged automatically (e.g. to mount your own `settings_local.py` into `web`, `celery` and `celery-beat`, or to expose additional ports).
 Call management commands with
 ```bash
 docker compose exec web ./manage.py [command]
 ```

For example `docker compose exec web ./manage.py createsuperuser` to create an additional superuser.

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
2. re-run `docker compose up -d --build` command
