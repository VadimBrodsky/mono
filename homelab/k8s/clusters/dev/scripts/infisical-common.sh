# Shared by the two Infisical commands.
export KUBECONFIG="$dev/.state/orbstack/kubeconfig"
context=admin@homelab-dev-orbstack
vault=Selfhosted
title=homelab-dev-infisical-backup

fail() {
  printf 'error: %s\n' "$*" >&2
  exit 1
}

[[ -s "$KUBECONFIG" && "$(kubectl config current-context)" == "$context" ]] ||
  fail "expected the local dev kubeconfig for $context"

kube() {
  kubectl --context "$context" -n infisical "$@"
}

database() {
  local primary
  primary="$(kube get cluster.postgresql.cnpg.io infisical-db -o jsonpath='{.status.currentPrimary}')"
  [[ -n "$primary" ]] || fail "Infisical PostgreSQL has no primary"
  kube exec -i "$primary" -c postgres -- "$@"
}

document_id() {
  op item list --vault "$vault" --format json | jq -er --arg title "$title" '
    map(select(.title == $title)) |
    if length == 0 then ""
    elif length == 1 and .[0].category == "DOCUMENT" then .[0].id
    else error("expected one matching 1Password Document")
    end'
}

# Prevent overlapping backup/restore commands on this OrbStack host.
lock="$dev/.state/orbstack/infisical.lock"
shlock -f "$lock" -p "$$" || fail "another Infisical command is running"
trap 'rm -f -- "$lock"' EXIT
work="$(mktemp -d "${TMPDIR:-/tmp}/infisical.XXXXXXXX")"
trap 'rm -rf -- "$work"; rm -f -- "$lock"' EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM
archive="$work/$title.tar.gz"

valid_credentials() {
  jq -e '
    keys == ["AUTH_SECRET", "ENCRYPTION_KEY", "INSTANCE_SETUP_TOKEN", "clientId", "clientSecret"]
    and all(.[]; type == "string" and length > 0 and test("^[A-Za-z0-9+/]+={0,2}$"))
  ' "$work/credentials.json" >/dev/null
}

publish_credentials() {
  jq -c '{apiVersion:"v1", kind:"Secret", type:"Opaque",
    metadata:{name:"infisical-runtime", namespace:"infisical"}, data:.}' \
    "$work/credentials.json" |
    kube apply --server-side --field-manager=dev-infisical-bootstrap "$@" -f - >/dev/null
}
