#!/usr/bin/env bash
set -euo pipefail
umask 077

homelab="${BUILD_WORKSPACE_DIRECTORY:?Run this script using bazel run}/homelab"
prod="$homelab/k8s/clusters/prod"
kubeconfig="$prod/.state/talos-kubeconfig"
context="admin@homelab-prod-talos"

die() { echo "error: $*" >&2; exit 1; }

kube() {
  kubectl --kubeconfig "$kubeconfig" --context "$context" "$@"
}

[[ $# == 0 ]] || die "usage: prod:flux"
command -v kubectl >/dev/null || die "kubectl is required"
command -v age-keygen >/dev/null || die "age-keygen is required"
[[ -s "$kubeconfig" ]] || die "run prod:up first"
[[ "$(kube config current-context)" == "$context" ]] ||
  die "prod kubeconfig does not select the expected context"
[[ "$(kube config view --minify -o 'jsonpath={.clusters[0].cluster.server}')" == 'https://192.168.4.4:6443' ]] ||
  die "prod kubeconfig does not point at the Talos API VIP"
if ! expected_recipient=$(awk '
  /^[[:space:]]*age:[[:space:]]+[^[:space:]]+[[:space:]]+# prod[[:space:]]*$/ {
    count++
    recipient = $2
  }
  END {
    if (count != 1) {
      exit 1
    }
    print recipient
  }
' "$homelab/.sops.yaml"); then
  die "homelab/.sops.yaml must contain exactly one 'age: <recipient> # prod' line"
fi
kube get secret onepassword-service-account-token -n external-secrets -o name >/dev/null
kube wait --for=condition=Ready node/talos-prod-01 node/talos-prod-02 node/talos-prod-03 --timeout=120s
kube apply -k "$homelab/k8s/platform/flux/install"
for controller in source-controller kustomize-controller; do
  kube -n flux-system rollout status "deployment/$controller" --timeout=300s
done

key_secret=$(kube -n flux-system get secret sops-age --ignore-not-found -o name)
if [[ -n "$key_secret" ]]; then
  if ! actual_recipient=$(kube -n flux-system get secret sops-age \
    -o 'jsonpath={.data.age\.agekey}' |
    base64 -d 2>/dev/null |
    age-keygen -y /dev/stdin 2>/dev/null); then
    die "invalid prod SOPS age identity"
  fi
  [[ "$actual_recipient" == "$expected_recipient" ]] ||
    die "prod SOPS age identity does not match homelab/.sops.yaml"
else
  command -v op >/dev/null || die "op is required to restore the prod SOPS key"
  identity=$(op document get homelab-prod-sops-age --vault Selfhosted)
  if ! actual_recipient=$(printf '%s\n' "$identity" |
    age-keygen -y /dev/stdin 2>/dev/null); then
    die "invalid prod SOPS age identity"
  fi
  if [[ "$actual_recipient" != "$expected_recipient" ]]; then
    die "prod SOPS age identity does not match homelab/.sops.yaml"
  fi
  printf '%s\n' "$identity" |
    kube -n flux-system create secret generic sops-age \
      --from-file=age.agekey=/dev/stdin
  unset identity
fi

kube apply -k "$prod/flux"
for component in flux-system prod-platform gateway-api-crds external-secrets cert-manager longhorn; do
  kube -n flux-system wait --for=condition=Ready "kustomization/$component" --timeout=1200s
done
