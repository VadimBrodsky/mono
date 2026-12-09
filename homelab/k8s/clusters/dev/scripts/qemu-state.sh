# Shared by the dev cluster lifecycle commands.
repo_dir="$PWD"
cluster_name="homelab-dev-talos"
state_dir="$repo_dir/.state"
qemu_state="$HOME/.talos/homelab-dev-qemu"
legacy_qemu_state="$state_dir/qemu-state"

mkdir -p "$state_dir"
chmod 700 "$state_dir"
lock_file="$state_dir/qemu-lifecycle.lock"
if ! shlock -f "$lock_file" -p "$$"; then
  echo "error: could not lock dev Talos state; check for another lifecycle command" >&2
  exit 1
fi
trap 'rm -f "$lock_file"' EXIT
sudo -v

# Talos v1.14.5 runs a per-node power controller on a dynamically allocated port.
# Read only the port from the launcher config, which also contains credentials.
find_qemu_launcher() {
  local node_config node_state launcher_port
  local -a configs
  configs=()
  while IFS= read -r node_config; do
    configs+=("$node_config")
  done < <(sudo find "$qemu_state/$cluster_name" -maxdepth 1 -type f -name '*.config')
  if [[ ${#configs[@]} -ne 1 ]]; then
    echo "error: expected one QEMU launcher config for $cluster_name" >&2
    return 1
  fi

  node_state="${configs[0]%.config}"
  launcher_pid="$(sudo cat "$node_state.pid")"
  if [[ ! "$launcher_pid" =~ ^[1-9][0-9]*$ ]] ||
    ! sudo lsof -a -p "$launcher_pid" -d 1 "$node_state.log" >/dev/null; then
    echo "error: the QEMU launcher for $cluster_name is not running; its disk state was preserved" >&2
    return 1
  fi
  launcher_port="$(sudo jq -er '.APIBindAddress.Port | numbers | select(. > 0 and . <= 65535)' "${configs[0]}")"
  launcher_url="http://127.0.0.1:$launcher_port"
}
