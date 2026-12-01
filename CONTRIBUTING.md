# Developing ELNX

## Contributing to ELNX

We value all community contributions to ELNX development.
You do not have to write code to help us with development, for instance finding and reporting bugs is sometimes more valuable than fixing them :)

## Run ELNX locally in DEBUG mode

> If you want to setup a production-like environment, please see the [./INSTALLATION.md] guide

Clone the repository on Linux.
Make sure you have uv with Python 3.14, Node.js 24 with npm, and Docker/Podman.

1. Start a development database, add `unaccent` extension. Consider changing the password.
   ```bash
   docker run -d --name elnx-db -p [::1]:5439:5432 \
     -e POSTGRES_USER=elnx -e POSTGRES_DB=elnx -e POSTGRES_PASSWORD=change-me \
     -v elnx-dev-db:/var/lib/postgresql postgres:19-alpine

   docker exec elnx-db psql -U elnx -d elnx -c 'CREATE EXTENSION IF NOT EXISTS unaccent'
   ```

1. Create `elnx/settings_local.py` with these development settings:
   ```python
   from .settings import *

   DEBUG = True
   DATABASES["default"].update(HOST="::1", PORT="5439", PASSWORD="change-me")
   DJANGO_VITE = {"default": {"dev_mode": True}}
   NOTIFICATIONS_FORCE_EMAIL = True
   EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
   ```

1. Initialize Django:
   ```bash
   export DJANGO_SETTINGS_MODULE=elnx.settings_local
   uv sync --locked
   uv run manage.py link_static --no-links
   uv run manage.py migrate
   uv run manage.py createsuperuser
   uv run manage.py runserver --nostatic
   ```

1. In a second terminal, install the frontend dependencies and start Vite.
   ```bash
   npm --prefix elnx/frontend ci
   npm --prefix elnx/frontend run dev
   ```


Open <http://localhost:8000> and sign in.
On subsequent runs, start the database with `docker start elnx-db`, launch Vite, and run the Django server with the same settings module.

For asynchronous jobs such as notebook exports, start Valkey on localhost port 6379 and run `DJANGO_SETTINGS_MODULE=elnx.settings_local uv run celery -A screenx worker -l info` in another terminal.

## Running tests and linters

Backend tests are run via pytest:

```bash
export DJANGO_SETTINGS_MODULE=elnx.settings_local
uv run pytest
```

For Python code, we use pyrefly and ruff as linters:

```bash
uv run ruff check
uv run pyrefly check --min-severity error
```

We have Playwright UI tests, some written in Python and some in JS, see instructions in [uitests/README.md].

## Filing a pull request

Fork the repository, commit your changes, and create a pull request on GitHub:

https://github.com/CZ-OPENSCREEN/elnx/pulls

Describe your changes concisely, do not use generative AI for the PR description and comments.
We welcome bug fixes and small and obvious improvements, please discuss with us before submiting a large pull request.

Note that this repository is a public projection of our internal monorepo.
It should not significant impact, but we'll transfer your commits via it, so commit hashes will change, PR might not appear merged, and your commit signatures will be removed.
We might also sometimes rewrite history and force-push the master branch (e.g. if we decide).
Use `git reset --hard upstream/master` to sync your local repository.
