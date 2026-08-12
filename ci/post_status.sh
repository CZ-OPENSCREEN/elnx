#!/usr/bin/env bash
set -euo pipefail

# Usage:
#   post_status.sh "name: my check" "failed" "description: Does some testing probably or IDK"
#
# status is one of: pending, running, success, failed, canceled, skipped

url="${4:-$CI_JOB_URL}"
json=$(
    NAME=$1 STATE=$2 DESCR=$3 URL=$url \
    jq --null-input '{state: $ENV.STATE, name: $ENV.NAME, target_url: $ENV.CI_JOB_URL, ref: $ENV.CI_COMMIT_REF_NAME, pipeline_id: $ENV.CI_PIPELINE_ID, description: $ENV.DESCR, target_url: $ENV.URL}'
)
echo "DEBUG post_status $json"
# https://docs.gitlab.com/api/commits/#set-commit-pipeline-status
curl -v --request POST \
    -H "JOB-TOKEN: $CI_JOB_TOKEN" \
    -H "Content-Type: application/json" \
    --data "$json" \
    "$CI_API_V4_URL/projects/$CI_PROJECT_ID/statuses/$CI_COMMIT_SHA"
