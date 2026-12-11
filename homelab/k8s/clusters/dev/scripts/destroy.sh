#!/usr/bin/env bash
set -euo pipefail
umask 077

source "${BUILD_WORKSPACE_DIRECTORY:?Run this script using bazel run}/homelab/k8s/clusters/dev/scripts/orbstack-state.sh"

if [[ -s "$cluster_state/state.yaml" ]]; then
  KUBECONFIG="$kubeconfig" TALOSCONFIG="$talosconfig" \
    talosctl cluster destroy --name "$cluster_name" --state "$state_dir"
else
  # The Docker provisioner writes state.yaml only after it has started the node.
  if [[ -n "$node_id" ]]; then
    docker --context orbstack stop --time 120 "$node_id" >/dev/null
    docker --context orbstack rm --volumes "$node_id"
  fi
  network_id="$(docker --context orbstack network ls -q \
    --filter "name=^${cluster_name}$" \
    --filter "label=talos.owned=true" \
    --filter "label=talos.cluster.name=$cluster_name")"
  if [[ -n "$network_id" ]]; then
    docker --context orbstack network rm "$network_id"
  fi
  if [[ -d "$cluster_state" ]]; then
    rmdir "$cluster_state"
  fi
fi

rm -f "$kubeconfig" "$talosconfig"
