#!/usr/bin/env bash
set -euo pipefail
umask 077

[[ $# -eq 0 ]] || { echo "usage: dev:backup-infisical" >&2; exit 2; }
dev="${BUILD_WORKSPACE_DIRECTORY:?Run using bazel run}/homelab/k8s/clusters/dev"
source "$dev/scripts/infisical-common.sh"

id="$(document_id)"
kube get secret infisical-runtime -o json | jq -ec \
  '.data | {ENCRYPTION_KEY, AUTH_SECRET, INSTANCE_SETUP_TOKEN, clientId, clientSecret}' \
  > "$work/credentials.json"
valid_credentials || fail "Infisical and its ESO credentials must be configured before backup"
[[ "$(database psql -XAt -d infisical -c 'SELECT EXISTS (SELECT 1 FROM public.organizations)')" == t ]] ||
  fail "Infisical has not been initialized"

database pg_dump --format=custom --dbname=infisical > "$work/db.dump"
tar -C "$work" -czf "$archive" db.dump credentials.json

if [[ -n "$id" ]]; then
  op document edit "$id" "$archive" --vault "$vault" >/dev/null
else
  id="$(op document create "$archive" --vault "$vault" --title "$title" | jq -er '.id')"
fi
op document get "$id" --vault "$vault" --out-file "$work/uploaded.tar.gz" --force
cmp -s "$archive" "$work/uploaded.tar.gz" || fail "the uploaded backup did not match"
echo "Backed up Infisical to $vault/$title."
