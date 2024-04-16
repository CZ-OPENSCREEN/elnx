# Installation

## Prerequisites

The ELNX system will use these system tools

- Python 3.9+
- [NGINX](https://www.nginx.com/)
- [PostgreSQL database](https://git.example/czos/server-install/-/blob/master/general/install_postgres.md)
- [uWsgi application server](https://git.example/czos/server-install/-/blob/master/general/setup_uwsgi.md)
- (python) virtualenv (not necessary but highly recommended), in this document will be used [virtualenvwrapper](https://virtualenvwrapper.readthedocs.io/en/latest/)
- [NodeJS v16](https://nodejs.org/en/download/package-manager)
- GIT

## App installation

1. Create virtal environment
```bash
mkvirtualenv elnx
cdvirtualenv
nano bin/postactivate
```
In postactivate script setup `DJANGO_SETTINGS_MODULE` env var and deploy script
```bash
export DJANGO_SETTINGS_MODULE=elnx.settings_local

deploy (){
        CURDIR=`pwd`;
        cdproject;
        cd elnx/frontend;
        npm run build && touch ../../cfg/*.ini &&
        cdproject && cd elnx/static/vue/js && find -name "*.js" -exec gzip -k {} \; &&
        cd ../css && find -name "*.css" -exec gzip -k {} \;  ;
        cd $CURDIR;
}
```
and cleanup in `bin/postdeactivate`
```bash
unset DJANGO_SETTINGS_MODULE
unset -f deploy
```
and re-activate to take effect

```bash
deactivate
workon elnx
```

2. clone ScreenX repository `git clone git@github.com:CZ-OPENSCREEN/elnx.git elnx`
3. clone ELNX repository inside ScreenX repository as ELNX is django app overtaking the role of main app:

```bash
cd elnx
git clone git@github.com:CZ-OPENSCREEN/elnx.git
echo `pwd` > ~/.virtualenvs/elnx/.project  # set project dir
```
4. Create local settings with server specific values:
```bash
cd elnx
nano setting_local.py
```
e.g.
```python
from .settings import *

DATABASES = {
    'default': {
        'NAME': 'elnx',
        'ENGINE': 'django.db.backends.postgresql_psycopg2',
        'ATOMIC_REQUESTS': True,
    }
}

DEBUG = False

ADMINS = (
    (u'Admin name', 'admin.mail@img.cas.cz'),
)


ALLOWED_HOSTS = ["elnx.org"]
X_FRAME_OPTIONS = 'SAMEORIGIN'
```
5. Install python dependencies `pip install -r requirements.txt`
6. Install JS dependencies
```bash
cd frontend
npm i
```
7. Create server configs
```bash
cdproject
mkdir log
mkdir cfg
cd cfg
nano elnx.ini  # uwsgi config
```

```ini
[uwsgi]
projectname = elnx
projectdomain = elnx.org
base = /home/elnx/elnx

pidfile = /run/uwsgi/%(projectname).pid
chdir = %(base)
env = DJANGO_SETTINGS_MODULE=elnx.settings_local
virtualenv = /home/elnx/.virtualenvs/elnx
pythonpath = %(virtualenv)/lib/python3.9:%(virtualenv)/lib/python3.9/site-packages
master = true
module = screenx.wsgi
socket = /run/uwsgi/%(projectname).sock
uid = elnx
gid = elnx
touch-reload = %p

chmod-socket = 666
umask = 0007

processes = 2
threads = 4

daemonize = %(base)/log/%(projectname)_uwsgi_@(exec://date +%%Y-%%m-%%d).log
log-reopen = true
```

# Update

```bash
workon elnx
git pull origin master
cd elnx
git pull origin master
cd ..
python manage.py migrate
python manage.py link_frontend -d elnx/frontend
cd elnx/frontend
npm i
deploy
```

## LDAP users

To pre-load users from LDAP, the prepare_img_users command can be used. To do that, the AUTH_LDAP_ENDPOINT Django settings variable has to be set up pointing to the csv endpoint with the list of active LDAP users in format: username,firstname,surname,group number,email (e.g., novakp,Petr,Novák,22,novakp@img.cas.cz).

```bash
python manage.py prepare_img_users
```

If the user group with the group number provided by the LDAP endpoint does exist in the database, the user is automatically assigned to this group. If not, the user is saved without the group membership which can be updated later through the Django admin interface (elnx.instance.url/admin).

To pre-load current IMG groups, you can use the user groups fixture (elnx/fixtures/usergroups.json) and load it using the Django loaddata command:

```bash
python manage.py loaddata elnx/fixtures/usergroups.json
```
After the users are prepared and assigned to their respective groups, the group admins (lab PIs) should be manually set up through the admin interface (elnx.instance.url/admin) in the user edit.

To disable LDAP users based on the LDAP endpoint, you can use the update_ldap_users Django command:
```bash
python manage.py update_ldap_users
```
Such users will be set as inactive and won't be able to log into the system.

To automatically add/update/disable LDAP users, you can use cron to periodically call the prepare_img_users and update_ldap_users commands.