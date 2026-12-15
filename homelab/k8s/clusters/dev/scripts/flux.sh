#!/usr/bin/env bash
set -euo pipefail
umask 077

cd "${BUILD_WORKSPACE_DIRECTORY:?Run this script using bazel run}/homelab/k8s/clusters/dev"

export KUBECONFIG="$PWD/.state/orbstack/kubeconfig"

command -v kubectl >/dev/null || { echo "error: kubectl is required" >&2; exit 1; }

if [[ $# -gt 1 ]] || [[ $# -eq 1 && $1 != --initialize ]]; then
  echo "usage: dev:flux [-- --initialize]" >&2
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

if ! kubectl --context "$CONTEXT" -n external-secrets \
  get secret onepassword-service-account-token -o name >/dev/null; then
  echo "error: bootstrap the 1Password token with dev:up or dev:seed-eso first" >&2
  exit 1
fi

kubectl --context "$CONTEXT" apply -k ../../platform/flux/install

for deployment in source-controller kustomize-controller; do
  kubectl --context "$CONTEXT" -n flux-system \
    rollout status "deployment/${deployment}" --timeout=300s
done

kubectl --context "$CONTEXT" apply -k flux

kubectl --context "$CONTEXT" -n flux-system wait \
  --for=condition=Ready gitrepository/homelab --timeout=300s

kubectl --context "$CONTEXT" -n flux-system wait \
  --for=condition=Ready kustomization/dev-infisical-db --timeout=1800s
kubectl --context "$CONTEXT" -n infisical wait \
  --for=create deployment/infisical --timeout=1800s

"$PWD/scripts/seed-infisical.sh" "$@"

if [[ ${1:-} == --initialize ]]; then
  kubectl --context "$CONTEXT" -n infisical rollout status deployment/infisical --timeout=300s
  kubectl --context "$CONTEXT" -n flux-system wait \
    --for=condition=Ready kustomization/traefik --timeout=1800s
  echo "Finish the initial Infisical setup at https://infisical.dev.brodsky.club (see readme.md)."
  exit 0
fi

kubectl --context "$CONTEXT" -n flux-system wait \
  --for=condition=Ready kustomization/flux-system --timeout=1800s

for kustomization in dev-platform local-path gateway-api-crds external-secrets cert-manager \
  dev-infisical-db dev-infisical dev-infisical-store; do
  kubectl --context "$CONTEXT" -n flux-system wait \
    --for=condition=Ready "kustomization/${kustomization}" --timeout=1800s
done

echo "Flux and dev platform prerequisites are ready."
