#!/usr/bin/env bash

set -e
set -x

env
# git clean -xfd

sed -i 's/ssh:\/\/git@git[.]example/https:\/\/gitlab-ci-token:\${CI_JOB_TOKEN}@git.example/g' requirements.txt
python -m venv "$VENV_PATH"
py=$VENV_PATH/bin/python 
$py -m pip install -r requirements.txt

# TODO: fix this madnes
rm -rf ../ontology ../sx-helpdesk sxhelpdesk || echo ok
pushd ..
    git clone https://gitlab-ci-token:${CI_JOB_TOKEN}@git.example/czos/ontology.git
    git clone https://gitlab-ci-token:${CI_JOB_TOKEN}@git.example/czos/czos-swdev/sx-helpdesk.git
popd
ln -s ../sx-helpdesk/sxhelpdesk sxhelpdesk

ls -la
ls -la ..

pushd frontend
    if ! npm ci; then
        npm install # TODO: fix lockfile
        git diff
        # TODO: exit 1
    fi
popd

