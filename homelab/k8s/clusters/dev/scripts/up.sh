#!/usr/bin/env bash
set -euo pipefail
umask 077

source "${BUILD_WORKSPACE_DIRECTORY:?Run this script using bazel run}/homelab/k8s/clusters/dev/scripts/orbstack-state.sh"
command -v kubectl >/dev/null || { echo "error: kubectl is required" >&2; exit 1; }

export KUBECONFIG="$kubeconfig" TALOSCONFIG="$talosconfig"
docker --context orbstack compose -f external/postgres/docker-compose.yaml up -d --wait

if [[ -n "$node_id" ]]; then
  if [[ ! -s "$cluster_state/state.yaml" || ! -s "$talosconfig" ]]; then
    echo "error: incomplete Talos provisioning; inspect the OrbStack node or run dev:destroy before retrying" >&2
    exit 1
  fi
  docker --context orbstack start "$node_id" >/dev/null
  if [[ ! -s "$kubeconfig" ]]; then
    talosctl kubeconfig "$kubeconfig"
  fi
else
  if [[ -d "$cluster_state" || -e "$kubeconfig" || -e "$talosconfig" ]]; then
    echo "error: OrbStack dev state exists without its node; run dev:destroy before recreating it" >&2
    exit 1
  fi
  talosctl cluster create docker \
    --name "$cluster_name" \
    --state "$state_dir" \
    --talosconfig-destination "$talosconfig" \
    --subnet 10.218.0.0/24 \
    --host-ip 127.0.0.1 \
    --exposed-ports 80:30080/tcp,443:30443/tcp \
    --image ghcr.io/siderolabs/talos:v1.14.5 \
    --kubernetes-version v1.35.8 \
    --workers 0 \
    --cpus-controlplanes 4 \
    --memory-controlplanes 6GiB \
    --config-patch-controlplanes @talos/controlplane-orbstack.patch.yaml
fi

context="admin@$cluster_name"
deadline=$((SECONDS + 180))
until kubectl --context "$context" get --raw=/readyz --request-timeout=5s >/dev/null 2>&1; do
  if (( SECONDS >= deadline )); then
    echo "error: timed out waiting for the OrbStack dev Kubernetes API" >&2
    kubectl --context "$context" get --raw=/readyz --request-timeout=5s
    exit 1
  fi
  sleep 2
done
kubectl --context "$context" wait --for=condition=Ready nodes --all --timeout=180s
kubectl --context "$context" -n kube-system rollout status daemonset/kube-proxy --timeout=180s
kubectl --context "$context" -n kube-system rollout status deployment/coredns --timeout=180s
kubectl --context "$context" get nodes

"$repo_dir/scripts/seed-eso.sh" "$@"
