#!/usr/bin/env bash
set -euo pipefail
umask 077

cd "${BUILD_WORKSPACE_DIRECTORY:?Run this script using bazel run}/homelab/k8s/clusters/dev"

export KUBECONFIG="$PWD/.state/orbstack/kubeconfig"

command -v kubectl >/dev/null || { echo "error: kubectl is required" >&2; exit 1; }

if [[ $# -gt 0 ]]; then
  echo "usage: dev:flux" >&2
  exit 2
fi

if [[ ! -s "$KUBECONFIG" ]]; then
  echo "error: Talos dev kubeconfig not found at $KUBECONFIG" >&2
  echo "Start the Talos dev cluster first." >&2
  exit 1
fi

CONTEXT="$(kubectl config current-context)"
if [[ "$CONTEXT" != "admin@homelab-dev-orbstack" ]]; then
  echo "error: expected dev context 'admin@homelab-dev-orbstack', got '$CONTEXT'" >&2
  exit 1
fi

kubectl --context "$CONTEXT" wait \
  --for=condition=Ready nodes --all --timeout=120s

kubectl --context "$CONTEXT" apply -k ../../platform/flux/install

for deployment in source-controller kustomize-controller; do
  kubectl --context "$CONTEXT" -n flux-system \
    rollout status "deployment/${deployment}" --timeout=300s
done

key_secret=$(kubectl --context "$CONTEXT" -n flux-system \
  get secret sops-age --ignore-not-found -o name)
if [[ -z "$key_secret" ]]; then
  command -v op >/dev/null && command -v age-keygen >/dev/null || {
    echo "error: op and age-keygen are required to restore the dev SOPS key" >&2
    exit 1
  }
  if ! expected_recipient=$(awk '
    NF == 4 && $1 == "age:" && $3 == "#" && $4 == "dev" {
      count++
      recipient = $2
    }
    END {
      if (count != 1) {
        exit 1
      }
      print recipient
    }
  ' ../../../.sops.yaml); then
    echo "error: homelab/.sops.yaml must contain exactly one 'age: <recipient> # dev' line" >&2
    exit 1
  fi
  identity=$(op document get homelab-dev-sops-age --vault Selfhosted)
  recipient=$(printf '%s\n' "$identity" | age-keygen -y)
  if [[ "$recipient" != "$expected_recipient" ]]; then
    echo "error: the 1Password age key does not match homelab/.sops.yaml" >&2
    exit 1
  fi
  printf '%s\n' "$identity" | kubectl --context "$CONTEXT" -n flux-system \
    create secret generic sops-age --from-file=age.agekey=/dev/stdin
  unset identity
fi

kubectl --context "$CONTEXT" apply -k flux

kubectl --context "$CONTEXT" -n flux-system wait \
  --for=condition=Ready gitrepository/homelab --timeout=300s

kubectl --context "$CONTEXT" -n flux-system wait \
  --for=condition=Ready kustomization/flux-system --timeout=1800s

for kustomization in dev-platform local-path gateway-api-crds cert-manager dev-cert-manager-credentials; do
  kubectl --context "$CONTEXT" -n flux-system wait \
    --for=condition=Ready "kustomization/${kustomization}" --timeout=1800s
done

echo "Flux and dev platform prerequisites are ready."
