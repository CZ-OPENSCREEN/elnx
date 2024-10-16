# Installation

## Prerequisites

The ELNX system will use these system tools

- Python 3.9+
- [NGINX](https://www.nginx.com/)
- [PostgreSQL database](https://git.example/czos/server-install/-/blob/master/general/install_postgres.md)
  - After creating database create also 'unaccent' extension using SQL command:
```sql
CREATE EXTENSION unaccent;
```
- [uWsgi application server](https://git.example/czos/server-install/-/blob/master/general/setup_uwsgi.md)
- [NodeJS v16](https://nodejs.org/en/download/package-manager)
- GIT

ELNX also uses [the EBI's Ontology Lookup Service](https://www.ebi.ac.uk/ols4) for the ontological description of projects/notebook records and needs to have access to its API at [https://www.ebi.ac.uk/ols4/api/](https://www.ebi.ac.uk/ols4/api/). If the server uses a proxy, the HTTP_PROXY and HTTPS_PROXY variables need to be set up in the Django ELNX settings_local.py configuration file.

### Optional
- (python) virtualenv (highly recommended), in this document will be used [virtualenvwrapper](https://virtualenvwrapper.readthedocs.io/en/latest/)
- Libre office for office documents preview `sudo yum install libreoffice-writer libreoffice-calc libreoffice-impress libreoffice-core`
- [FFmpeg](https://ffmpeg.org/) for converting video files to web compatible format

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
        PROJ_DIR=`cat $VIRTUAL_ENV/.project`;
        cd $PROJ_DIR;
        cd elnx/frontend;
        npm run build && touch ../cfg/*.ini &&
        cd $PROJ_DIR && cd elnx/static/vue/js && find -name "*.js" -exec gzip -k {} \; &&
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
3. clone ELNX inside ScreenX repository as ELNX is django app overtaking the role of main app:

```bash
cd elnx
git clone git@github.com:CZ-OPENSCREEN/elnx.git
echo `pwd` > $VIRTUAL_ENV/.project  # set project dir
```
4. Create local settings with server specific values:
```bash
cd elnx
cp setting_local.py.sample setting_local.py
cp setting_ldap.py.sample setting_ldap.py
nano setting_local.py
nano setting_ldap.py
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
cd elnx/cfg
cp elnx_uwsgi.ini.sample elnx_uwsgi.ini  # uwsgi config
cp elnx_nginx.conf.sample elnx_nginx.conf  # nginx config
nano elnx_uwsgi.ini
nano elnx_nginx.conf
```
8. Create database structure and populate it with initial data, link statics
```bash
cdproject
python manage.py migrate
python manage.py loaddata screenx/fixtures/PESettings.json
python manage.py loaddata elnx/fixtures/permissiongroups.json
python manage.py link_static
python manage.py link_frontend -d elnx/frontend
```

9. User groups import (optional)
```bash
cdproject
python manage.py loaddata elnx/fixtures/usergroups.json
```

# Update

```bash
workon elnx
git pull origin master
cd elnx
git pull origin master
cd ..
pip install -r elnx/requirements.txt
python manage.py migrate
python manage.py link_frontend -d elnx/frontend
python manage.py link_static
cd elnx/frontend
npm i
deploy
```

## LDAP users

Following custom commands require positional argument 'mode' with possible values: 1) dry - command simulation with no changes in the database; 2) execute - executes the command. 

To pre-load users from LDAP, the prepare_img_users command can be used. To do that, the AUTH_LDAP_ENDPOINT Django settings variable has to be set up pointing to the csv endpoint with the list of active LDAP users in format: username,firstname,surname,group number,email (e.g., novakp,Petr,Novák,22,novakp@img.cas.cz).

```bash
python manage.py prepare_img_users execute
```

If the user group with the group number provided by the LDAP endpoint does exist in the database, the user is automatically assigned to this group. If not, the user is saved without the group membership which can be updated later through the Django admin interface (elnx.instance.url/admin).

```
After the users are prepared and assigned to their respective groups, the group admins (lab PIs) should be manually set up through the admin interface (elnx.instance.url/admin) in the user edit.

To disable LDAP users based on the LDAP endpoint, you can use the update_ldap_users Django command:
```bash
python manage.py update_ldap_users execute
```
Such users will be set as inactive and won't be able to log into the system.

To automatically add/update/disable LDAP users, you can use cron to periodically call the prepare_img_users and update_ldap_users commands.

## User groups
To pre-load current IMG groups (optional), you can use the user groups fixture (elnx/fixtures/usergroups.json) and load it using the Django loaddata command:

```bash
python manage.py loaddata elnx/fixtures/usergroups.json
