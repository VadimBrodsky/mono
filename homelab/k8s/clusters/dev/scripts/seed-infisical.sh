#!/usr/bin/env bash
set -euo pipefail
umask 077

if [[ $# -gt 1 || ( $# -eq 1 && $1 != --initialize && $1 != --set-eso ) ]]; then
  echo "usage: dev:seed-infisical [--initialize | --set-eso]" >&2
  exit 2
fi
dev="${BUILD_WORKSPACE_DIRECTORY:?Run using bazel run}/homelab/k8s/clusters/dev"
source "$dev/scripts/infisical-common.sh"

kube get secret infisical-runtime --ignore-not-found -o json > "$work/runtime.json"
if [[ ${1:-} == --set-eso ]]; then
  [[ -s "$work/runtime.json" ]] || fail "initialize Infisical first"
  read -rp "Infisical ESO client ID: " client_id
  printf 'Infisical ESO client secret: ' >&2
  read -rs client_secret
  printf '\n' >&2
  [[ -n "$client_id" && -n "$client_secret" ]] || fail "both ESO credentials are required"
  printf '%s\n%s\n' "$client_id" "$client_secret" | jq -Rs \
    '{data: (split("\n") | {clientId:(.[0]|@base64), clientSecret:(.[1]|@base64)})}' > "$work/eso.json"
  kube patch secret infisical-runtime --type=merge --patch-file "$work/eso.json"
  exit 0
fi

if [[ -s "$work/runtime.json" ]]; then
  if [[ ${1:-} != --initialize ]]; then
    jq -ec '.data' "$work/runtime.json" > "$work/credentials.json"
    valid_credentials || fail "finish first-time setup with dev:seed-infisical -- --set-eso"
  fi
  echo "Infisical already has its startup Secret."
  exit 0
fi

id="$(document_id)"
[[ "$(database psql -XAt -d infisical -v ON_ERROR_STOP=1 -c \
  "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
   WHERE c.relkind IN ('r','p','v','m','f','S')
     AND n.nspname <> 'information_schema' AND n.nspname !~ '^pg_';")" == 0 ]] ||
  fail "refusing to seed a nonempty Infisical database"

if [[ ${1:-} == --initialize ]]; then
  [[ -z "$id" ]] || fail "a backup exists; run dev:seed-infisical without --initialize"
  openssl rand -base64 32 > "$work/encryption"
  openssl rand -base64 32 > "$work/auth"
  openssl rand -hex 16 > "$work/setup"
  jq -n --rawfile encryption "$work/encryption" --rawfile auth "$work/auth" --rawfile setup "$work/setup" '
    {ENCRYPTION_KEY:$encryption, AUTH_SECRET:$auth, INSTANCE_SETUP_TOKEN:$setup}
    | map_values(rtrimstr("\n") | @base64)' > "$work/credentials.json"
else
  [[ -n "$id" ]] || fail "no backup in $vault/$title; use --initialize for a new instance"
  op document get "$id" --vault "$vault" --out-file "$archive" --force
  gzip -t "$archive"
  [[ "$(tar -tzf "$archive")" == $'db.dump\ncredentials.json' ]] || fail "unexpected backup contents"
  tar -xOzf "$archive" credentials.json > "$work/credentials.json"
  valid_credentials || fail "invalid credentials in the backup"
  publish_credentials --dry-run=server
  tar -xOzf "$archive" db.dump | database pg_restore --dbname=infisical --role=infisical \
    --no-owner --no-privileges --single-transaction 2> "$work/restore.log" ||
    fail "PostgreSQL restore failed; Infisical was not started"
fi

publish_credentials
echo "Infisical startup credentials are in place."
