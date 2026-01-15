#!/usr/bin/env bash

set -e
set -x

env
# git clean -xfd

sed -i 's/ssh:\/\/git@git[.]example/https:\/\/gitlab-ci-token:\${CI_JOB_TOKEN}@git.example/g' requirements.txt
python -m venv /tmp/venv-screenx
py=/tmp/venv-screenx/bin/python 
$py -m pip install -r requirements.txt

rm -rf ../ontology ../sx-helpdesk sxhelpdesk || echo ok

pushd ..
    git clone https://gitlab-ci-token:${CI_JOB_TOKEN}@git.example/czos/ontology.git
    git clone https://gitlab-ci-token:${CI_JOB_TOKEN}@git.example/czos/czos-swdev/sx-helpdesk.git
popd

ln -s ../sx-helpdesk/sxhelpdesk sxhelpdesk
ls -la
ls -la ..

pushd frontend
    npm ci || npm install # TODO: fix lockfile
popd

# TODO: wait for startup?
psql -h host.containers.internal -p 5432 -U postgres -c "select 1"
# psql -h host.containers.internal -p 5432 -U postgres -c "create database screenx_test;"
# psql -h host.containers.internal -p 5432 -U postgres -d screenx_test -c "create extension rdkit;"
# psql -h host.containers.internal -p 5439 -U postgres -c "select 1" || echo "not works"
# psql -h sx-postgres -p 5439 -U postgres -c "select 1" || echo "not works"
# psql -h sx-postgres -p 5432 -U postgres -c "select 1" || echo "not works"
# # psql -h ::1 -p 5439 -U postgres -c "select 1" || echo "ip broken"
#
# cp ci/settings_local_ci.py screenx
export DJANGO_SETTINGS_MODULE=ci.settings_local_ci

$py -m screenx.tests.run_tests
#
git diff

