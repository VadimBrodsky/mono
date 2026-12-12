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

Prerequisites: OrbStack running, signed-in `op`, `talosctl`, `kubectl`, `jq`.

```shell
bazel run //homelab/k8s/clusters/dev:up        # create/start node and seed ESO token (pass `-- <field>` to override label `credential`)
bazel run //homelab/k8s/clusters/dev:flux      # install Flux once manifests are on main
bazel run //homelab/k8s/clusters/dev:down      # stop node, preserve state and PVCs
bazel run //homelab/k8s/clusters/dev:destroy   # delete node, credentials, Docker network, and all local PVCs
bazel run //homelab/k8s/clusters/dev:seed-eso  # reseed the ESO 1Password token separately
```

- **Traefik dashboard:** `https://traefik.dev.brodsky.club`, or `kubectl --context admin@homelab-dev-orbstack -n traefik port-forward deployment/traefik 9001:9001`.
- **Observability:** Dev-only stack (`grafana.dev.brodsky.club`). See `k8s/platform/observability/README.md`.
- **Legacy QEMU dev cluster:** Retired manifests/scripts are at git commit `d3820c52a5404851b9e96d7a748d53aa07d2a854`.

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
| `postgres-cnpg-dev-bifrost` | `username` (`bifrost`), `credential` | CNPG + Bifrost |
| `bifrost-dev` | `encryption-key`, `setup-token` | Bifrost provider key encryption and first-admin setup |
| `authelia-dev` | `session-secret`, `storage-encryption-key`, `reset-password-jwt-secret`, `oidc-hmac-secret`, `oidc-issuer-private-key.pem` (top-level file attachment), `linkding-client-secret`, `linkding-client-secret-hash` | Authelia + Linkding OIDC |
| `authelia-user-01` | `user`, `displayname`, `password-hash`, `email` | Authelia file user DB (`authelia-users` ExternalSecret) |

### Dev CloudNativePG & Wallabag

Dev runs single-instance PostgreSQL 18.7 (`apps-db`, 1 Gi `local-path` PVC) serving Wallabag, Miniflux, Linkding, and Bifrost over TLS (`sslmode=require` to `apps-db-rw.postgres-cnpg.svc.cluster.local:5432`).

On a fresh dev cluster, Wallabag's init container runs migrations without creating a user. Create the first admin interactively:

```shell
kubectl -n wallabag exec -it deployment/wallabag -c wallabag -- \
  su -s /bin/sh -c 'php bin/console --env=prod fos:user:create --super-admin' nobody
```

### Bifrost (dev only)

Bifrost uses its own `bifrost` database on `apps-db` for configuration and
request logs. The Bifrost pod has no PVC. Create the two Bifrost items in
`homelab-dev` before Flux reconciles, using independent random values for the
password, encryption key, and setup token. Keep the encryption key stable: it
protects provider keys stored in PostgreSQL.

After `dev-bifrost` is Ready, select the dev context and forward the Service:

```shell
kubectl -n bifrost port-forward service/bifrost 8080:8080
```

At `http://localhost:8080`, enable dashboard password protection using the
setup token and confirm inference authentication is enabled. Add the OpenAI
key under **Models → Model Providers**, then create an inference virtual key.
Once admin authentication is verified, remove `suspend: true` from
`k8s/clusters/dev/flux/bifrost-route.yaml` in Git to enable
`https://bifrost.dev.brodsky.club`. Test that anonymous inference is rejected
and that an authenticated streaming request succeeds. After replacing the
Bifrost pod, confirm the provider settings and request history are still present.
Before rebuilding dev with an empty database, restore `suspend: true` in Git
so the new instance starts with the same port-forward-only setup.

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
