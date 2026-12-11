# Shared by the OrbStack dev lifecycle commands.
cd "${BUILD_WORKSPACE_DIRECTORY:?Run this script using bazel run}/homelab/k8s/clusters/dev"
repo_dir="$PWD"
cluster_name="homelab-dev-orbstack"
node_name="$cluster_name-controlplane-1"
state_dir="$repo_dir/.state/orbstack"
cluster_state="$state_dir/$cluster_name"
kubeconfig="$state_dir/kubeconfig"
talosconfig="$state_dir/talosconfig"

for tool in docker talosctl shlock; do
  command -v "$tool" >/dev/null || { echo "error: $tool is required" >&2; exit 1; }
done

docker_host="$(docker context inspect orbstack --format '{{.Endpoints.docker.Host}}')"
if [[ "$docker_host" != unix:///* || ! -S "${docker_host#unix://}" ]]; then
  echo "error: OrbStack's local Docker socket is unavailable; start OrbStack first" >&2
  exit 1
fi
export DOCKER_HOST="$docker_host"
unset DOCKER_CONTEXT

docker --context orbstack info >/dev/null
mkdir -p "$state_dir"
chmod 700 "$state_dir"
lock_file="$state_dir/lifecycle.lock"
if ! shlock -f "$lock_file" -p "$$"; then
  echo "error: another OrbStack dev lifecycle command is running" >&2
  exit 1
fi
trap 'rm -f "$lock_file"' EXIT

node_id="$(docker --context orbstack ps -aq \
  --filter "name=^/${node_name}$" \
  --filter "label=talos.owned=true" \
  --filter "label=talos.cluster.name=$cluster_name")"
