#!/usr/bin/env bash

set -euo pipefail
echo -e "\e[0Ksection_start:$(date +%s):section_pip_install[collapsed=true]\r\e[0Kuv sync --locked"

    # Configure Git to use HTTPS instead of SSH for GitLab repos
    git config --global url."https://gitlab-ci-token:${CI_JOB_TOKEN}@git.example/".insteadOf \
                            'git@git.example/'

    uv sync --locked

echo -e "\e[0Ksection_end:$(date +%s):section_pip_install\r\e[0K"

# make sure requirements.txt is up-to-date
uv export --format requirements-txt --no-hashes --no-dev > requirements.txt
if ! git diff --exit-code requirements.txt; then
    cat <<END
        requirements.txt is out of sync with uv.lock (see the diff above)
        Run the following command to fix the issue:

            uv export --format requirements-txt --no-hashes --no-dev > requirements.txt
END
    exit 1
fi

echo -e "\e[0Ksection_start:$(date +%s):section_git_install[collapsed=true]\r\e[0Kclone git dependencies"

# TODO: fix this madnes
rm -rf ../ontology ../sx-helpdesk sxhelpdesk || true
pushd ..
    git clone "https://gitlab-ci-token:${CI_JOB_TOKEN}@git.example/czos/ontology.git"
    git clone "https://gitlab-ci-token:${CI_JOB_TOKEN}@git.example/czos/czos-swdev/sx-helpdesk.git"
popd
ln -s ../sx-helpdesk/sxhelpdesk sxhelpdesk

ls -la
ls -la ..

echo -e "\e[0Ksection_end:$(date +%s):section_git_install\r\e[0K"
