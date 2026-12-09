#!/usr/bin/env bash
set -euo pipefail
umask 077

cd "${BUILD_WORKSPACE_DIRECTORY:?Run this script using bazel run}/homelab/k8s/clusters/dev"
source scripts/qemu-state.sh

if ! sudo test -d "$qemu_state/$cluster_name"; then
  echo "No Talos QEMU cluster at $qemu_state/$cluster_name"
  exit 0
fi

find_qemu_launcher
# A guest-only shutdown would cause the launcher to start QEMU again.
curl --fail --silent --show-error --noproxy '*' --max-time 10 \
  -X POST "$launcher_url/poweroff?grace-period=90s"

# The power controller acknowledges the request before QEMU has exited.
deadline=$((SECONDS + 105))
while pgrep -P "$launcher_pid" -f '(^|/)qemu-system-aarch64( |$)' >/dev/null; do
  if (( SECONDS >= deadline )); then
    echo "error: timed out waiting for the Talos VM to shut down" >&2
    exit 1
  fi
  sleep 1
done
echo "Talos VM is powered off; cluster state is preserved."
