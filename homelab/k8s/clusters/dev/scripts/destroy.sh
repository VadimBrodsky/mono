#!/usr/bin/env bash
set -euo pipefail
umask 077

cd "${BUILD_WORKSPACE_DIRECTORY:?Run this script using bazel run}/homelab/k8s/clusters/dev"
source scripts/qemu-state.sh

for cluster_state in "$qemu_state" "$legacy_qemu_state"; do
  if sudo test -d "$cluster_state/$cluster_name"; then
    sudo -E talosctl cluster destroy \
      --name "$cluster_name" \
      --state "$cluster_state"
  fi
done

rm -f "$state_dir"/{talos-kubeconfig,talosconfig,controlplane.yaml,worker.yaml}
