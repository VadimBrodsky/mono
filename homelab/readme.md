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
    │   └── lib/                # Shared shell helpers (seed-eso, set-context)
    └── platform/               # Cluster controllers and services
        ├── flux/install/       # Pinned Flux v2.10.0 bundle
        └── flux/overlays/      # Per-cluster platform Flux Kustomizations (dev/, prod/)
```

Platform components live under `k8s/platform/`: `gateway-api`, `external-secrets` (plus `onepassword/{dev,prod}`), `cert-manager`, `traefik`, `cloudnative-pg`, `radar`, `local-path` (dev), `tailscale` (dev), `observability` (dev), `authelia` (dev), `longhorn` (prod), and `kube-vip` (prod).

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

Prerequisites: OrbStack running, signed-in `op`, `talosctl`, `kubectl`, `jq`. First-time Infisical initialization also uses `openssl`.

```shell
bazel run //homelab/k8s/clusters/dev:up        # create/start node and seed ESO token (pass `-- <field>` to override label `credential`)
bazel run //homelab/k8s/clusters/dev:flux      # install Flux and restore Infisical once manifests are on main
bazel run //homelab/k8s/clusters/dev:down      # stop node, preserve state and PVCs
bazel run //homelab/k8s/clusters/dev:destroy   # delete node, credentials, Docker network, and all local PVCs
bazel run //homelab/k8s/clusters/dev:seed-eso  # reseed the ESO 1Password token separately
```

- **Traefik dashboard:** `https://traefik.dev.brodsky.club`, or `kubectl --context admin@homelab-dev-orbstack -n traefik port-forward deployment/traefik 9001:9001`.
- **Observability:** Dev-only stack (`grafana.dev.brodsky.club`). See `k8s/platform/observability/README.md`.
- **Legacy QEMU dev cluster:** Retired manifests/scripts are at git commit `d3820c52a5404851b9e96d7a748d53aa07d2a854`.

### Dev Infisical

Infisical is available over the dev tailnet at <https://infisical.dev.brodsky.club>. Flux runs it with its own CloudNativePG database (5 GiB `local-path`) and an internal, ephemeral Redis. ESO connects to the internal Infisical Service using the read-only `infisical-dev` store. Existing dev consumers remain on their current store during the recovery trial.

On the **first** deployment only:

1. Run `bazel run //homelab/k8s/clusters/dev:flux -- --initialize` once the manifests are on `main`. Source the dev `scripts/set-context.sh`, then get the setup token: `kubectl -n infisical get secret infisical-runtime -o json | jq -r '.data.INSTANCE_SETUP_TOKEN | @base64d'`.
2. Create the administrator in the web UI and create the Secret Manager project `homelab-dev` (slug `homelab-dev`, environment `dev`). Import the dev values you want to migrate. To preserve existing ESO references on cutover, use `/<1Password item>/<field>` (for example, `/litellm-dev/master-key`), including the PEM contents for the Authelia attachment.
3. Create a machine identity with the project **Viewer** role and Universal Auth. Run `bazel run //homelab/k8s/clusters/dev:seed-infisical -- --set-eso` to enter its client ID and secret. Run the backup command to save the first copy.

```shell
bazel run //homelab/k8s/clusters/dev:backup-infisical  # replace the stored backup with the current instance
bazel run //homelab/k8s/clusters/dev:seed-infisical    # restore an empty database or skip an initialized instance
```

The single Document `Selfhosted/homelab-dev-infisical-backup` contains a PostgreSQL dump and the matching runtime Secret (Infisical keys and ESO login). Take a backup after changes you want to keep and before `dev:destroy`. A plain `dev:flux` on a recreated cluster restores the dump in one PostgreSQL transaction, then applies the runtime Secret to start Infisical. If the restore fails, fix the error and retry. If the database committed but the Secret write failed, the next run stops rather than overwriting that database; verify the database and recover the startup Secret from the same archive, or restore to a fresh empty database.

### Dev 1Password Secrets

Bootstrap token lives in the operator-only `Selfhosted` vault (`homelab-dev-service-account` → `credential`), scoped to read only `homelab-dev`.

Required items in `homelab-dev`:

| Item | Fields | Used by |
| --- | --- | --- |
| `cloudflare` | `credential` | cert-manager DNS-01 (`*.dev.brodsky.club`) |
| `tailscale-operator` | `client_id`, `client_secret` | Tailscale Operator (see `k8s/platform/tailscale/README.md`) |
| `observability-grafana` | `credential` | Grafana admin password |
| `observability-pushover` | `user-key`, `app-token` | Alertmanager Pushover notifications |
| `postgres-cnpg-dev-smoke` | `username` (`smoke`), `credential` | CNPG `apps-db` initial smoke DB |
| `postgres-cnpg-dev-wallabag` | `username` (`wallabag`), `credential` | CNPG + Wallabag |
| `postgres-cnpg-dev-miniflux` | `username` (`miniflux`), `credential`, `admin-password` | CNPG + Miniflux (initial user `vadim`) |
| `postgres-cnpg-dev-linkding` | `username` (`linkding`), `credential` | CNPG + Linkding |
| `postgres-cnpg-dev-litellm` | `username` (`litellm`), `credential` | CNPG + LiteLLM |
| `litellm-dev` | `master-key`, `salt-key`, `username`, `password` | LiteLLM admin and encryption settings |
| `postgres-cnpg-dev-bifrost` | `username` (`bifrost`), `credential` | Retained Bifrost database credential |
| `bifrost-dev` | `encryption-key`, `setup-token` | Retained Bifrost 1Password item |
| `authelia-dev` | `session-secret`, `storage-encryption-key`, `reset-password-jwt-secret`, `oidc-hmac-secret`, `oidc-issuer-private-key.pem` (top-level file attachment), `linkding-client-secret`, `linkding-client-secret-hash` | Authelia + Linkding OIDC |
| `authelia-user-01` | `user`, `displayname`, `password-hash`, `email` | Authelia file user DB (`authelia-users` ExternalSecret) |

### Dev CloudNativePG & Wallabag

Dev runs single-instance PostgreSQL 18.7 (`apps-db`, 1 Gi `local-path` PVC) serving Wallabag, Miniflux, Linkding, and LiteLLM over TLS (`sslmode=require` to `apps-db-rw.postgres-cnpg.svc.cluster.local:5432`). The Bifrost database and its 1Password items are retained for the legacy data and credentials.

On a fresh dev cluster, Wallabag's init container runs migrations without creating a user. Create the first admin interactively:

```shell
kubectl -n wallabag exec -it deployment/wallabag -c wallabag -- \
  su -s /bin/sh -c 'php bin/console --env=prod fos:user:create --super-admin' nobody
```

### LiteLLM (dev only)

LiteLLM is available at <https://litellm.dev.brodsky.club/ui/>. The admin
login is stored in the `litellm-dev` item in `homelab-dev`. In LiteLLM's
**Models** UI, add a model and its provider credentials, then create inference
virtual keys for clients.

LiteLLM stores configuration and spend data in the `litellm` database on
`apps-db`; the pod has no PVC. The database and shared PostgreSQL PVC retain
configuration and spend history across pod replacement. Spend logs are
retained for seven days, with prompt and response bodies disabled.

### Authentication (Authelia, dev only)

Authelia runs in dev (`auth.dev.brodsky.club`) using the file user backend and SQLite on a 1 Gi `local-path` PVC, reconciled by `dev-platform`. Linkding (`linkding.dev.brodsky.club`) is its OIDC client. Authelia is not yet deployed to prod (prod should use PostgreSQL storage).

Helper commands for `authelia-dev` / `authelia-user-01` secrets:

```shell
openssl rand -hex 32                                                                          # reset-password-jwt-secret (>=64 hex chars)
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048                                  # oidc-issuer-private-key.pem attachment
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
  - `homelab-prod-service-account`: `credential` (scoped to `homelab-prod` only)
  - `homelab-prod-talos-secrets`: 1Password Document (`secrets.yaml`), generated **once**:

    ```bash
    set -o pipefail
    talosctl gen secrets --talos-version v1.14.6 --output-file - |
      op document create - --vault Selfhosted \
        --title homelab-prod-talos-secrets --file-name secrets.yaml
    ```

- `homelab-prod` vault items:

| Item | Fields | Used by |
| --- | --- | --- |
| `cloudflare` | `credential` | cert-manager DNS-01 (`*.brodsky.club` → `traefik/prod-wildcard-tls`) |
| `postgres-cnpg-prod-miniflux` | `username` (`miniflux`), `password` | CNPG `apps-db` + Miniflux |
| `postgres-cnpg-prod-linkding` | `username` (`linkding`), `password` | CNPG `apps-db` + Linkding |

### Bring-up

```shell
bazel run //homelab/k8s/clusters/prod:plan      # saves encrypted plan in k8s/clusters/prod/.state/
bazel run //homelab/k8s/clusters/prod:up        # applies VM creation/no-op plan, configures Talos, bootstraps etcd, seeds ESO
bazel run //homelab/k8s/clusters/prod:flux      # installs Flux and applies k8s/clusters/prod/flux/
bazel run //homelab/k8s/clusters/prod:seed-eso  # reseed the ESO 1Password token separately
```

- Use `prod:up -- --resume` if VMs exist and Talos bootstrap or ESO seeding needs retry; the script intentionally refuses a second `etcd` bootstrap once attempted.
- Encrypted OpenTofu state (`proxmox.tfstate`) and generated configs live in ignored `k8s/clusters/prod/.state/`; back up `proxmox.tfstate` off-host.

### What Prod Reconciles

- **Platform (`k8s/platform/flux/overlays/prod/`):** Gateway API CRDs, ESO + 1Password store, cert-manager (staging → production `*.brodsky.club` wildcard cert), Longhorn, CloudNativePG, kube-vip, Traefik, and Radar (`radar.brodsky.club`).
- **In-cluster workloads (`k8s/clusters/prod/flux/`):**
  - `apps-db` (CNPG PostgreSQL 18.7, 1 instance, 10 Gi Longhorn PVC) with `miniflux` and `linkding` databases/roles.
  - **Miniflux** (`miniflux.brodsky.club`) — runtime migrations (`RUN_MIGRATIONS=0`), admin creation, and auto-archiving are disabled; run schema migrations explicitly before image upgrades.
  - **Linkding** (`linkding.brodsky.club`) — 2 Gi Longhorn PVC with `Recreate` strategy.
  - **Longhorn UI** (`longhorn.brodsky.club`) and **whoami** (`whoami.brodsky.club`, temporary ingress smoke test).
- **LAN-backed EndpointSlice services:**
  - Reconciled in prod: `biggie`, `pbs`, `unraid`, `unifi` (prod-only), `audiobookshelf`, `grimmory`, `immich`, `romm`, `stash`, `kitchenspeaker`, `sync` (Syncthing GUI), plus internal ClusterIP `postgres` (`192.168.4.222`).
  - Staged / unselected in both clusters: `stremio`.

## Workflow

`Edit manifests → Test in dev → Update prod overlay/selection → Merge to main → Flux reconciles`

Keep secrets, kubeconfigs, and OpenTofu state out of Git.
