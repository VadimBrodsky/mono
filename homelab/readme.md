# Homelab

GitOps Kubernetes infrastructure managed with Kustomize and Flux. Dev runs single-node Talos in OrbStack Docker; prod runs three Talos VMs on Proxmox (`biggie`) provisioned with OpenTofu.

## Layout

```text
homelab/
├── terraform/proxmox/          # OpenTofu prod VM provisioning and node inventory (cluster.json)
└── k8s/
    ├── apps/<app>/             # Shared base/ plus overlays/{dev,prod}/
    ├── clusters/
    │   ├── dev/                # OrbStack Talos patch, Bazel scripts, dev Flux root
    │   ├── prod/               # Prod Talos patch, OpenTofu/bootstrap/Bazel scripts, prod Flux root
    │   └── lib/                # Shared shell helpers (set-context)
    └── platform/               # Cluster controllers and services
        ├── flux/install/       # Pinned Flux v2.10.0 bundle
        └── flux/overlays/      # Per-cluster platform Flux Kustomizations (dev/, prod/)
```

Platform components live under `k8s/platform/`: `gateway-api`, `cert-manager`, `traefik`, `cloudnative-pg`, `radar`, `local-path` (dev), `tailscale` (dev), `observability` (dev), `authelia`, `longhorn` (prod), and `kube-vip` (prod).

## Shell Context & K9s

Source the context helper so `KUBECONFIG` is exported into your current shell (do not run via Bazel):

```shell
source homelab/k8s/clusters/dev/scripts/set-context.sh   # admin@homelab-dev-orbstack
source homelab/k8s/clusters/prod/scripts/set-context.sh  # admin@homelab-prod-talos
```

Optional prod overrides: `HOMELAB_PROD_CONTEXT`, `HOMELAB_PROD_KUBECONFIG`.

Read-only K9s without changing your shell context:

```shell
bazel run //homelab/k8s/clusters/dev:k9s
bazel run //homelab/k8s/clusters/prod:k9s
```

Inspect or reconcile Flux:

```shell
flux get sources all
flux get kustomizations -A
flux reconcile kustomization <name> -n flux-system --with-source
```

## Development Cluster (OrbStack Talos)

Single schedulable Talos `v1.14.5` (Kubernetes `v1.35.8`) container in OrbStack Docker on `10.218.0.0/24`. Traefik NodePorts map to Mac loopback `80`/`443`; Tailscale exposes `*.dev.brodsky.club` privately over the tailnet (see `k8s/platform/tailscale/README.md`). Local state and kubeconfig live in the ignored `k8s/clusters/dev/.state/orbstack/`. Storage uses `local-path` (`/var/local-path-provisioner`).

Prerequisites: OrbStack running, `talosctl`, `kubectl`, and `jq`. The first `dev:flux` on a new cluster also needs `age-keygen` and a signed-in `op` session to restore the dev age key.

```shell
bazel run //homelab/k8s/clusters/dev:up        # create/start the node
bazel run //homelab/k8s/clusters/dev:flux      # install Flux and restore the age key if missing
bazel run //homelab/k8s/clusters/dev:down      # stop node, preserve state and PVCs
bazel run //homelab/k8s/clusters/dev:destroy   # delete node, credentials, Docker network, and all local PVCs
```

- **Traefik dashboard:** `https://traefik.dev.brodsky.club`, or `kubectl --context admin@homelab-dev-orbstack -n traefik port-forward deployment/traefik 9001:9001`.
- **Observability:** Dev-only stack (`grafana.dev.brodsky.club`). See `k8s/platform/observability/README.md`.
- **Legacy QEMU dev cluster:** Retired manifests/scripts are at git commit `d3820c52a5404851b9e96d7a748d53aa07d2a854`.

### Dev SOPS Secrets

Dev credential values live in `*.sops.yaml` files alongside the dev overlays. `.sops.yaml` contains the public age recipient. For a fresh cluster, run `dev:flux` once the manifests are on `main`: it restores the matching private identity from the 1Password Document `Selfhosted/homelab-dev-sops-age` into `flux-system/sops-age`. Flux then decrypts locally; ordinary reconciliation does not contact 1Password.

Edit dev credentials with `sops edit <file.sops.yaml>` using the dev age identity. Keep database credentials synchronized between the application's Secret and its CNPG role Secret. Restart a workload that consumes a changed value through an environment variable once Flux has applied it.

### Dev CloudNativePG & Wallabag

Dev runs single-instance PostgreSQL 18.7 (`apps-db`, 1 Gi `local-path` PVC) serving Wallabag, Miniflux, Linkding, and LiteLLM over TLS (`sslmode=require` to `apps-db-rw.postgres-cnpg.svc.cluster.local:5432`). The Bifrost database and its role credential are retained for legacy data.

On a fresh dev cluster, Wallabag's init container runs migrations without creating a user. Create the first admin interactively:

```shell
kubectl -n wallabag exec -it deployment/wallabag -c wallabag -- \
  su -s /bin/sh -c 'php bin/console --env=prod fos:user:create --super-admin' nobody
```

### LiteLLM (dev and prod)

LiteLLM is available at <https://litellm.dev.brodsky.club/ui/>. The admin
login is stored in `k8s/apps/litellm/overlays/dev/auth-secret.sops.yaml`. In LiteLLM's
**Models** UI, add a model and its provider credentials, then create inference
virtual keys for clients.

The LAN-only prod URL is <https://litellm.brodsky.club/ui/>.
Prod uses native Authelia OIDC with MFA; membership in `litellm-admins` grants
admin access, initially through the existing `root` admin account. Use scoped
LiteLLM virtual keys for API clients after configuring the prod models and
provider credentials. Bootstrap password login is disabled by
`disable_env_credential_login`; the prod fallback login remains at
<https://litellm.brodsky.club/fallback/login>. If Authelia is unavailable,
revert `disable_env_credential_login` via GitOps, then use that endpoint with
the existing bootstrap credentials in the SOPS-encrypted
`k8s/apps/litellm/overlays/prod/auth-secret.sops.yaml` Secret
(`litellm-auth-sops`).

LiteLLM stores configuration and spend data in the `litellm` database on
`apps-db` in both environments; prod starts with a fresh dedicated database.
The pod has no PVC, and the database plus shared PostgreSQL PVC retain
configuration and spend history across pod replacement. Spend logs are
retained for seven days, with prompt and response bodies disabled, in both
environments.

Rollback: revert the prod LiteLLM route commit first, then preserve the
`litellm` database and LiteLLM salt key while rolling back the workload.

#### Personal ChatGPT Plus (prod only)

Use model `chatgpt-plus` at `https://litellm.brodsky.club/v1` with a virtual
key for the `chatgpt-plus-personal` team. Usage counts toward the connected
ChatGPT account's allowance, so keep that team's keys personal.

The SOPS-encrypted OAuth seed initializes the `litellm-chatgpt-tokens` PVC
only when `auth.json` is missing. LiteLLM updates the token on that volume
when it refreshes. Preserve the PVC during rollouts. If the login is revoked,
reauthorize outside the pod, update the seed, and deliberately replace the
stale token file; restarting alone does not replace it.

### Authentication (Authelia)

Dev uses `auth.dev.brodsky.club` and SQLite on a 1 Gi `local-path` PVC. Prod uses `auth.brodsky.club` and a dedicated `authelia` database on CNPG `apps-db`. Both use a SOPS-encrypted file user database, with a separate user list and credentials per cluster. Linkding is the native OIDC client for each cluster; prod LiteLLM is also an Authelia OIDC client with MFA for `litellm-admins`.

In prod, `auth.brodsky.club` resolves on the LAN and from Linkding pods to Traefik at `192.168.4.5`. The Authelia login for everyday bookmarks is `vadim` (`Selfhosted/homelab-prod-authelia-owner` in 1Password). The separate Linkding admin signs in as `root` (`Selfhosted/homelab-prod-authelia-admin`).

Production Linkding uses OIDC for browser and admin sign-in. Linkding associates OIDC logins by email, so keep each Authelia email aligned with the corresponding Linkding account. Verify that OIDC opens the separate `root` admin before rolling out the OIDC-only Linkding overlay. Existing API tokens still work.

When CNPG renews the `apps-db` server CA, refresh `k8s/platform/authelia/overlays/prod/postgres-ca.crt` before the checked-in copy expires. Use only `ca.crt` from the server CA Secret reported by the `apps-db` Cluster, and verify it against the server certificate for `apps-db-rw.postgres-cnpg.svc.cluster.local`. The generated ConfigMap name changes with the CA and triggers an Authelia rollout.

Helper commands for the SOPS credentials and user database in `k8s/platform/authelia/overlays/dev/`:

```shell
openssl rand -hex 32                                                                          # reset-password-jwt-secret (>=64 hex chars)
 openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048                                  # OIDC issuer private key
docker run --rm -it authelia/authelia:4.39.28 authelia crypto hash generate argon2            # user password-hash
docker run --rm -it authelia/authelia:4.39.28 authelia crypto hash generate pbkdf2 --variant sha512  # linkding-client-secret-hash
```

## Production Cluster (Proxmox Talos)

OpenTofu manages three schedulable Talos `v1.14.6` (Kubernetes `v1.35.8`) control-plane VMs on `biggie` (each 2 vCPUs, 4 GiB RAM, 32 GiB OS disk, 48 GiB Longhorn disk). etcd and 3-replica Longhorn tolerate one VM outage, but all VMs share one physical host/NVMe and a degraded Proxmox boot mirror—maintain off-host backups.

### LAN Addressing (`vmbr0`, DHCP `.6`–`.254`)

| Address | Assignment | Notes |
| --- | --- | --- |
| `192.168.4.1` | UniFi gateway | Existing |
| `192.168.4.4` | Kubernetes API (`:6443`) | Talos `Layer2VIPConfig`, outside DHCP |
| `192.168.4.5` | Traefik ingress (`:80`/`:443`) | kube-vip `LoadBalancer` Service IP, outside DHCP |
| `192.168.4.63` | Tailscale LXC | Existing |
| `192.168.4.187` | `pods` VM | Existing; unmanaged |
| `192.168.4.199` | Unraid VM | Existing |
| `192.168.4.200` | `biggie` Proxmox host | Existing (`https://192.168.4.200:8006/`) |
| `192.168.4.201` | Proxmox Backup Server VM | Existing |
| `192.168.4.210` | `talos-prod-01` (VM `210`) | DHCP MAC `02:54:41:4c:04:d2` |
| `192.168.4.211` | `talos-prod-02` (VM `211`) | DHCP MAC `02:54:41:4c:04:d3` |
| `192.168.4.212` | `talos-prod-03` (VM `212`) | DHCP MAC `02:54:41:4c:04:d4` |
| `192.168.4.222` | PostgreSQL LXC | Existing; exposed internally via `postgres` Service |
| `192.168.4.223` | MySQL LXC | Existing |

Point LAN DNS records for `<app>.brodsky.club` at `192.168.4.5`. Keep public DNS and WAN forwarding disabled.

### Prerequisites

- Operator Mac tools: OpenTofu `1.13.9`, `talosctl` (`1.14.x`), `kubectl`, `jq`, signed-in `op`.
- Trust Biggie's Proxmox CA (`/etc/pve/pve-root-ca.pem`) on the Mac; never set `insecure = true`.
- Biggie ISO: `local:iso/talos-metal-amd64.iso` (Talos `v1.14.6` Image Factory schematic in `terraform/proxmox/cluster.json`, SHA-256 `c746f7f7035b9b603417beedecb3612fd5ee52938cd51c7f7a3b1639f4e05ba3`, includes `iscsi-tools`, `util-linux-tools`, `qemu-guest-agent`; OVMF without Secure Boot).
- Proxmox API token `rofu@pve!homelab` scoped to `/vms/210`–`/vms/212`, `/storage/biggie-npool`, `/storage/local`, `/sdn/zones/localnetwork/vmbr0`, `/nodes/biggie`.
- Operator-only `Selfhosted` vault items:
  - `rofu@pve`: `token-id` (`rofu@pve!homelab`), `token-secret`
  - `homelab-prod-opentofu`: `passphrase` (>= 16 chars, encrypts state and plans)
  - `homelab-prod-talos-secrets`: 1Password Document (`secrets.yaml`), generated **once**:

    ```bash
    set -o pipefail
    talosctl gen secrets --talos-version v1.14.6 --output-file - |
      op document create - --vault Selfhosted \
        --title homelab-prod-talos-secrets --file-name secrets.yaml
    ```

### Bring-up

```shell
bazel run //homelab/k8s/clusters/prod:plan      # saves encrypted plan in k8s/clusters/prod/.state/
bazel run //homelab/k8s/clusters/prod:up        # applies VM creation/no-op plan, configures Talos, bootstraps etcd
bazel run //homelab/k8s/clusters/prod:flux      # installs Flux and applies k8s/clusters/prod/flux/
```

- Use `prod:up -- --resume` if VMs exist and Talos bootstrap needs retry; the script intentionally refuses a second `etcd` bootstrap once attempted.
- Encrypted OpenTofu state (`proxmox.tfstate`) and generated configs live in ignored `k8s/clusters/prod/.state/`; back up `proxmox.tfstate` off-host.

### Prod SOPS Key

Prod has a separate age identity from dev. `.sops.yaml` selects the public recipient for `*.sops.yaml` files under prod app and platform overlays. `prod:flux` checks `flux-system/sops-age` before applying the prod GitOps root. If the Secret is absent, it restores the identity from the operator-only 1Password Document `Selfhosted/homelab-prod-sops-age`; if present, it validates the existing identity. A recipient mismatch stops bootstrap. Install `age-keygen` on the operator workstation and sign in to `op` when restoring the key.

Prod credentials use SOPS, with Flux decrypting them locally using the prod age identity.

### What Prod Reconciles

- **Platform (`k8s/platform/flux/overlays/prod/`):** Gateway API CRDs, SOPS-backed credentials, cert-manager (staging → production `*.brodsky.club` wildcard cert), Longhorn, CloudNativePG, kube-vip, Traefik, and Radar (`radar.brodsky.club`).
- **In-cluster workloads (`k8s/clusters/prod/flux/`):**
   - `apps-db` (CNPG PostgreSQL 18.7, 1 instance, 10 Gi Longhorn PVC) with `miniflux`, `linkding`, `authelia`, and `litellm` databases/roles.
  - **Miniflux** (`miniflux.brodsky.club`) — runtime migrations (`RUN_MIGRATIONS=0`), admin creation, and auto-archiving are disabled; run schema migrations explicitly before image upgrades.
  - **Linkding** (`linkding.brodsky.club`) — 2 Gi Longhorn PVC with `Recreate` strategy.
  - **LiteLLM** (`litellm.brodsky.club/ui/`, LAN-only) — native Authelia OIDC/MFA admin access through `litellm-admins`, scoped virtual keys for API clients, and a fresh dedicated `litellm` database.
  - **Longhorn UI** (`longhorn.brodsky.club`) and **whoami** (`whoami.brodsky.club`, temporary ingress smoke test).
- **LAN-backed EndpointSlice services:**
  - Reconciled in prod: `biggie`, `pbs`, `unraid`, `unifi` (prod-only), `audiobookshelf`, `grimmory`, `immich`, `romm`, `stash`, `kitchenspeaker`, `sync` (Syncthing GUI), plus internal ClusterIP `postgres` (`192.168.4.222`).
  - Staged / unselected in both clusters: `stremio`.

## Workflow

`Edit manifests → Test in dev → Update prod overlay/selection → Merge to main → Flux reconciles`

Keep secrets, kubeconfigs, and OpenTofu state out of Git.
