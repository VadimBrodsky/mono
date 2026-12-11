#!/usr/bin/env bash
set -euo pipefail
umask 077

source "${BUILD_WORKSPACE_DIRECTORY:?Run this script using bazel run}/homelab/k8s/clusters/dev/scripts/orbstack-state.sh"

if [[ -z "$node_id" ]]; then
  echo "No OrbStack dev Talos node"
  exit 0
fi

docker --context orbstack stop --time 120 "$node_id" >/dev/null
echo "OrbStack dev Talos node stopped; cluster state is preserved."
