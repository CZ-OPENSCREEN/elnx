#!/usr/bin/env bash

set -e
set -x

python --version
node --version
npm --version

sed -i 's/ssh:\/\/git@git[.]example/https:\/\/gitlab-ci-token:\${CI_JOB_TOKEN}@git.example/g' requirements.txt
python -m venv "$VENV_PATH"
py=$VENV_PATH/bin/python 
echo -e "\e[0Ksection_start:`date +%s`:section_pip_install\r\e[0Kpip install"
$py -m pip install -r requirements.txt
echo -e "\e[0Ksection_end:`date +%s`:section_pip_install\r\e[0K"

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
    if ! npm ci --verbose; then
        npm install # TODO: fix lockfile
        git diff
        # TODO: exit 1
    fi
popd

