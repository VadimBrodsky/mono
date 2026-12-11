# Homelab

Infrastructure and Kubernetes configuration for the **homelab**, managed alongside application code in this monorepo.

The setup separates cluster provisioning, bootstrap, and Kubernetes workloads. Dev runs Talos in OrbStack Docker; prod runs Talos VMs. Flux reconciles each cluster from Git.

## Folder structure

```text
homelab/
├── terraform/
│   └── proxmox/                # Proxmox VM provisioning
└── k8s/
    ├── apps/                   # Application manifests and environment overlays
    │   └── <app>/              # Shared base plus cluster-specific overlays
    │       ├── base/
    │       └── overlays/
    │           ├── dev/
    │           └── prod/
    ├── clusters/
    │   ├── dev/
    │   │   ├── scripts/        # Dev lifecycle and access scripts
    │   │   ├── talos/          # Talos dev machine configuration
    │   │   ├── external/       # Dev PostgreSQL and Adminer
    │   │   └── flux/           # Dev Flux root and selected declarations
    │   ├── prod/
    │   │   ├── scripts/        # Prod lifecycle, Talos bootstrap, and access scripts
    │   │   └── flux/           # Prod Flux root and ingress smoke test
    │   └── lib/                # Shared shell helpers
    └── platform/               # Shared cluster services and controllers
        ├── flux/install/       # Pinned Flux controller and CRD bundle
        ├── gateway-api/        # Cluster-wide Gateway API CRDs
        ├── external-secrets/   # External Secrets Operator
        └── traefik/            # Traefik controller and Gateway
```

This tree summarizes the directory layout rather than listing every manifest.

## Responsibilities

### Infrastructure: `terraform/proxmox/`

Provisions the VMs that will host the prod Kubernetes cluster.

Intended responsibilities include VM resources, disks, network configuration, and initial VM settings. Kubernetes application deployment belongs under `k8s/`, not Terraform.

### Cluster operations: `k8s/clusters/<cluster>/scripts/`

Contains each cluster's provisioning, bootstrap, Flux, and access scripts.
Run its Bazel targets from the cluster directory with `bazel run :<target>`.

### Kubernetes configuration: `k8s/`

Describes the workloads and platform services that run inside each cluster.

- `apps/`: cluster-agnostic app resources in each app's `base/`, with only cluster-specific changes in its `overlays/<cluster>/` directories.
- `platform/`: cluster services such as routing controllers, certificate management, and operators.
- `clusters/<cluster>/flux/`: cluster-specific Flux bootstrap root and the Flux
  `Kustomization` declarations selecting apps and platform components.
- `platform/flux/install/`: pinned Flux installation manifests only.

## Environments

### Development

Runs on the Mac using one schedulable Talos container in OrbStack Docker.

- Talos configuration: `k8s/clusters/dev/talos/`
- Flux entry point: `k8s/clusters/dev/flux/`
- Platform selection: `k8s/platform/flux/overlays/dev/`, via the `dev-platform` Flux Kustomization
- Application customizations: `k8s/apps/*/overlays/dev/`

Start OrbStack and sign in to `op`. From the monorepo root:

```shell
bazel run //homelab/k8s/clusters/dev:up
```

`up` starts PostgreSQL and Adminer, then creates or starts the Talos `v1.14.5`
node and seeds the 1Password Service Account token. It uses OrbStack's Docker
socket explicitly and needs Docker Compose, `talosctl`, `kubectl`, `jq`, and
`op`. Talos credentials and kubeconfig are under the ignored
`k8s/clusters/dev/.state/orbstack/`. The Docker network is `10.218.0.0/24`;
Traefik's HTTP and HTTPS NodePorts are published on Mac loopback ports `80`
and `443`. The Tailscale ingress still serves the standard dev hostnames
once Flux reconciles.

- `bazel run //homelab/k8s/clusters/dev:down` stops the node; `up` starts it
  again with its cluster state and PVC data.
- `bazel run //homelab/k8s/clusters/dev:destroy` removes the dev node, its
  local PVC data and credentials, and its Docker network. PostgreSQL,
  Adminer, and the PostgreSQL volume have their own Compose lifecycle.

The `postgres.postgres.svc.cluster.local:5432` Service reaches PostgreSQL
15.17 through OrbStack's host gateway and the Mac's published port `15432`.
The Compose volume persists across restarts and `docker compose down`.
Only use `docker compose down -v` to intentionally delete the database.

Flux installs Local Path Provisioner with `local-path` as the default dev
StorageClass. Dev PVCs are stored under `/var/local-path-provisioner` in the
Talos node's Docker volume. Prod uses Longhorn.

Run `bazel run //homelab/k8s/clusters/dev:flux` once for a new cluster, after
the OrbStack manifests are published to `main`. It uses the OrbStack dev
kubeconfig. The pinned Flux release requires Kubernetes 1.35.2 or newer;
dev uses 1.35.8.

`up` bootstraps the 1Password Service Account token after starting Talos. Create a
Service Account for the intended vault and store its token in a privileged
1Password item that the Service Account cannot read. This step only seeds the
token Secret; no SecretStore, ExternalSecret, or certificate resources are
installed yet.

The bootstrap helper requires the 1Password CLI to be signed in, plus `op`,
`jq`, and `kubectl` on `PATH`. If token seeding fails, `up` exits before Flux
installation; fix the reported issue and rerun `up`.
The default 1Password field label is `credential`; pass another field label to
`up` after `--` if needed:

```shell
bazel run //homelab/k8s/clusters/dev:up -- token
```

The helpers use their respective Talos kubeconfigs and fetch the bootstrap
tokens from the `Selfhosted` vault: `homelab-dev-service-account` for dev and
`homelab-prod-service-account` for prod. The dev Service Account reads
application secrets from `homelab-dev`. Both helpers require a signed-in `op`
session, `jq`, and `kubectl`. `up` seeds the token automatically; to reseed it
separately, run the matching target:

```shell
bazel run //homelab/k8s/clusters/dev:seed-eso
bazel run //homelab/k8s/clusters/prod:seed-eso
```

The helper writes the token only to a temporary file and creates the bootstrap
Secret in the cluster; the token is not stored in Git. Keep separate Service
Accounts and token items for dev and prod.

Inspect and reconcile Flux resources with the dev kubeconfig selected:

```shell
export KUBECONFIG="$PWD/homelab/k8s/clusters/dev/.state/orbstack/kubeconfig"
flux get sources all
flux get kustomizations -A
flux reconcile kustomization <name> -n flux-system --with-source
```

Select OrbStack for dev work or explicitly select the retained kind context:

```shell
source homelab/k8s/clusters/dev/scripts/set-context.sh
source homelab/k8s/clusters/dev/scripts/set-context.sh kind
source homelab/k8s/clusters/prod/scripts/set-context.sh
```

Dev defaults to `admin@homelab-dev-orbstack`. Prod defaults to
`admin@homelab-prod-talos` in its generated Talos
kubeconfig. `HOMELAB_PROD_CONTEXT` and `HOMELAB_PROD_KUBECONFIG` are optional
overrides for the sourced prod helper. Source these helpers rather than
running them through Bazel: a child process cannot set `KUBECONFIG` in the
calling shell.

To open K9s on OrbStack dev in read-only mode without changing
your shell context, run `bazel run :k9s` from `homelab/k8s/clusters/dev/`,
or `bazel run //homelab/k8s/clusters/dev:k9s` from the monorepo root.

#### Legacy QEMU dev cluster

For recovery or future Longhorn tests, the QEMU lifecycle scripts and dev
manifests are available at `d3820c52a5404851b9e96d7a748d53aa07d2a854`.
Pin any restored QEMU dev cluster's Flux source to that revision before
resuming reconciliation. Current dev manifests use OrbStack networking and
local-path storage.

#### Traefik

Connect to admin panel

```shell
kubectl --context admin@homelab-dev-orbstack -n traefik port-forward deployment/traefik 9001:9001
```

#### CloudNativePG smoke database

Dev Flux deploys a single-instance PostgreSQL 18.7 cluster, `apps-db`, with a
1 GiB `local-path` PVC.
Before the first Flux reconciliation, create `postgres-cnpg-dev-smoke` in the
`homelab-dev` 1Password vault with `username` set to `smoke` and a random
password in the concealed `credential` field. Flux waits for ESO to sync the
credential before creating the `smoke` database and its owner.

From the monorepo root, select OrbStack dev and check the cluster, PVC, and
read/write Service:

```shell
source homelab/k8s/clusters/dev/scripts/set-context.sh
kubectl -n postgres-cnpg get cluster apps-db
kubectl -n postgres-cnpg get pvc
kubectl -n postgres-cnpg get endpointslice -l kubernetes.io/service-name=apps-db-rw
```

Once the cluster is healthy and its PVC is `Bound`, connect from a temporary
in-cluster client and enter the 1Password credential at the prompt:

```shell
kubectl -n postgres-cnpg run cnpg-smoke-client --rm -it --restart=Never \
  --image=postgres:18.7 --command -- \
  psql -W 'postgresql://smoke@apps-db-rw.postgres-cnpg.svc.cluster.local:5432/smoke?sslmode=require'
```

Write a marker and exit `psql`:

```sql
CREATE TABLE IF NOT EXISTS persistence_check (id integer PRIMARY KEY);
INSERT INTO persistence_check VALUES (1) ON CONFLICT DO NOTHING;
```

List the database pod with `kubectl -n postgres-cnpg get pods -l cnpg.io/cluster=apps-db`,
then delete only that pod. Wait for its replacement to become Ready, reconnect
with the temporary client, and run `SELECT id FROM persistence_check;` to
verify that the row survived. Do not delete the PVC for this test.

#### Dev app databases on CloudNativePG

Wallabag, Miniflux, and Linkding use fresh databases on `apps-db`. No data is
copied from Compose PostgreSQL; its service remains available to other apps.
Wallabag and Linkding keep their existing PVCs.

Before reconciling, create these items in the `homelab-dev` 1Password vault.
Give each item its own random password in the concealed `credential` field:

| Item | `username` | Additional field |
| --- | --- | --- |
| `postgres-cnpg-dev-wallabag` | `wallabag` | |
| `postgres-cnpg-dev-miniflux` | `miniflux` | `admin-password`, a separate password for the initial Miniflux user `vadim` |
| `postgres-cnpg-dev-linkding` | `linkding` | |

`dev-postgres-cnpg-databases` waits for the database roles, databases, and
CNPG-side credentials before the app overlays reconcile. Each app overlay
keeps its existing namespace and syncs its own credential there. Pods wait
for their required Secrets before starting. The apps require TLS to
`apps-db-rw.postgres-cnpg.svc.cluster.local:5432` without verifying the server
certificate.

Wallabag prepares an empty database during pod initialization using the
2.6.17 image's Doctrine migrations and initial settings. It creates no app
user. After the deployment is ready, create the first admin interactively;
enter the username, email, and a distinct password at the prompts:

```shell
kubectl -n wallabag exec -it deployment/wallabag -c wallabag -- \
  su -s /bin/sh -c 'php bin/console --env=prod fos:user:create --super-admin' nobody
```

### Prod

OpenTofu manages three VMs on Biggie, each with 2 vCPUs, 4 GiB RAM, a 32 GiB
OS disk, and a 48 GiB Longhorn disk. All three are schedulable Talos control
planes. etcd and the three Longhorn replicas can tolerate one VM going
down, but all replicas share one physical host and NVMe. The Proxmox boot
mirror is degraded and its repair is deferred. Keep an off-host recovery
plan before migrating production data.

#### LAN addressing

The VMs use untagged `vmbr0`. UniFi serves DHCP from `192.168.4.6` through
`192.168.4.254`; the Talos VM MACs below match the UniFi reservations and
`terraform/proxmox/cluster.json`.

| Address | Assignment | Type |
| --- | --- | --- |
| `192.168.4.1` | UniFi gateway | Existing |
| `192.168.4.4` | Kubernetes API, TCP `6443` | Talos Layer 2 VIP, outside DHCP |
| `192.168.4.5` | Traefik app ingress, TCP `80`/`443` | kube-vip Service IP, outside DHCP |
| `192.168.4.63` | Tailscale LXC | Existing |
| `192.168.4.187` | `pods` VM | Existing; not managed by OpenTofu |
| `192.168.4.199` | Unraid VM | Existing |
| `192.168.4.200` | Biggie Proxmox host | Existing |
| `192.168.4.201` | Proxmox Backup Server VM | Existing |
| `192.168.4.210` | `talos-prod-01` (VM `210`) | DHCP reservation: `02:54:41:4c:04:d2` |
| `192.168.4.211` | `talos-prod-02` (VM `211`) | DHCP reservation: `02:54:41:4c:04:d3` |
| `192.168.4.212` | `talos-prod-03` (VM `212`) | DHCP reservation: `02:54:41:4c:04:d4` |
| `192.168.4.222` | PostgreSQL LXC | Existing; leave in place |
| `192.168.4.223` | MySQL LXC | Existing |

`kubectl` uses the Talos API VIP at `.4`; `talosctl` uses the three node addresses
directly for bootstrap and recovery. The prod kube-vip DaemonSet advertises `.5`
in Layer 2 mode for the Traefik `LoadBalancer` Service. For app cutover, add
individual LAN DNS records for `<app>.brodsky.club`
pointing to `.5`, starting with a smoke-test name. Keep public app addresses
and WAN forwarding disabled. Use dev's cert-manager workflow (Cloudflare
DNS-01 with Let's Encrypt staging first, then trusted issuance) with a separate
prod `*.brodsky.club` certificate. ESO will read the prod Cloudflare token from
`homelab-prod` (`cloudflare` → `credential`). Prod Flux waits for the staging
certificate before requesting the trusted certificate, which cert-manager
stores in `traefik/prod-wildcard-tls`. The Traefik load balancer and smoke-test
route are separate from certificate issuance.

#### Prerequisites

- On the operator Mac, install OpenTofu `1.13.9`, `talosctl` compatible with
  Talos `1.14.x`, `kubectl`, `jq`, and the 1Password CLI. Sign in to `op`.
- Trust Biggie's Proxmox cluster CA on the Mac before running OpenTofu. Get
  `/etc/pve/pve-root-ca.pem` from Biggie over trusted SSH. The API endpoint is
  `https://192.168.4.200:8006/`; do not disable certificate verification.
- Biggie needs `local:iso/talos-metal-amd64.iso`, the Talos Image Factory
  `v1.14.6` standard amd64 ISO for the schematic in `cluster.json`. The
  uploaded ISO and a fresh Image Factory download both hashed to
  `c746f7f7035b9b603417beedecb3612fd5ee52938cd51c7f7a3b1639f4e05ba3`.
  The VMs use OVMF without Secure Boot. The matching installer retains
  `iscsi-tools`, `util-linux-tools`, and `qemu-guest-agent`.
- Give both `rofu@pve` and its privilege-separated token `rofu@pve!homelab`
  scoped grants: allocate, configure, audit and power-manage only `/vms/210`
  through `/vms/212`; audit and allocate space on `/storage/biggie-npool`;
  audit `/storage/local`; use `/sdn/zones/localnetwork/vmbr0`; and read
  `/nodes/biggie`. No root or provider SSH credentials are required.
- In the operator-only **Selfhosted** vault, use `rofu@pve` with fields
  `token-id` (the full token ID) and `token-secret`. Add
  `homelab-prod-opentofu` with a strong random `passphrase` (at least 16
  characters) and `homelab-prod-service-account` with a `credential` field.
  This service account must have read access to **homelab-prod** only, not
  Selfhosted.
- Generate the prod Talos secrets bundle **once**, as a 1Password Document.
  Do not regenerate it for retries or recovery. From a Bash shell:

  ```bash
  set -o pipefail
  talosctl gen secrets --talos-version v1.14.6 --output-file - |
    op document create - --vault Selfhosted \
      --title homelab-prod-talos-secrets --file-name secrets.yaml
  ```

#### Bring-up

From the monorepo root, run each step separately:

```shell
bazel run //homelab/k8s/clusters/prod:plan
bazel run //homelab/k8s/clusters/prod:up
bazel run //homelab/k8s/clusters/prod:flux
```

1. `plan` saves an encrypted plan. Review it: the initial plan should create
   only the three Talos VMs. `up` accepts only VM creation and no-op changes,
   and requires a typed confirmation. There is no prod `down` target.
2. `up` applies the saved plan, then uses `talosctl` to configure the VMs from
   `k8s/clusters/prod/talos/controlplane.patch.yaml`, the node inventory, and
   the 1Password secrets bundle. It bootstraps etcd, verifies the cluster, and
   seeds the ESO token using the generated prod kubeconfig. If VM creation
   succeeded but bootstrap or token seeding failed, use
   `bazel run //homelab/k8s/clusters/prod:up -- --resume`.
   If VM creation itself failed, review a fresh plan instead. If etcd bootstrap
   was attempted but no member now responds, inspect etcd before attempting
   recovery; the script intentionally refuses to bootstrap a second time.
3. Once the platform manifests are on `main`, `flux` installs the pinned Flux
   bundle and applies the single root at `k8s/clusters/prod/flux/`. That root
   self-syncs and selects `k8s/platform/flux/overlays/prod/` (Gateway API, ESO,
   cert-manager, Longhorn, kube-vip, and Traefik), the `whoami` ingress smoke
   test, and the selected EndpointSlice-backed services. The web routes
   forward to existing LAN hosts; PostgreSQL is an internal ClusterIP
   Service. Select other apps and cut over their DNS records explicitly.

OpenTofu state and plans, the bootstrap marker, and generated admin configs
are in the ignored `k8s/clusters/prod/.state/`. Back up the encrypted
`proxmox.tfstate` off-host and keep the passphrase recoverable in 1Password.
To open K9s on prod in read-only mode without changing your shell context,
run `bazel run :k9s` from `homelab/k8s/clusters/prod/`, or
`bazel run //homelab/k8s/clusters/prod:k9s` from the monorepo root.

#### Traefik smoke test

Before merging the ingress manifests for the first time, confirm from the LAN
that `192.168.4.5` is unused. After Flux reconciles, check that all three kube-vip
pods are ready, the Traefik Service has `.5`, and the Gateway is programmed:

```shell
kubectl -n kube-vip-system get daemonset kube-vip
kubectl -n traefik get service traefik
kubectl -n traefik wait gateway/traefik --for=condition=Programmed --timeout=60s
```

From a LAN client, verify both ports without changing DNS:

```shell
curl --fail --resolve whoami.brodsky.club:80:192.168.4.5 \
  http://whoami.brodsky.club/
curl --fail --resolve whoami.brodsky.club:443:192.168.4.5 \
  https://whoami.brodsky.club/
```

Both should return the `whoami` response. Before moving app records, verify that
HTTPS recovers after restarting the kube-vip pod on the node advertising `.5`.
Then add the LAN DNS record for `whoami.brodsky.club` and repeat the HTTPS
test without `--resolve`. Remove `whoami.yaml` from the prod Flux root's resource
list when the temporary smoke route is no longer needed.

### EndpointSlice migration status

Prod Flux has reconciled the seven LAN-backed routes for Biggie, Unraid,
Audiobookshelf, Grimmory, Immich, RomM, and Stash, plus the internal PostgreSQL
Service.

| Service | Local Flux selection | Verification |
| --- | --- | --- |
| Sync (Syncthing GUI) | Dev and prod | GUI backend TLS verified. |
| PBS (Proxmox Backup Server) | Dev and prod | Web backend TLS verified; native backup and restore are still untested. |
| KitchenSpeaker | Dev and prod | Route unverified. |
| Stremio | Neither | Manifests are staged; the backend refused connections at the last check. |

None of the entries in the table were deployed through live prod Flux at the
last check. Live dev reconciliation and DNS cutover for these routes are
unverified. Dev wildcard DNS remains deferred.

## Authentication

Authelia is configured as the shared authentication provider for cluster apps.
Its dev manifests are not yet reconciled. Manage its Kubernetes resources with
Kustomize and Flux; do not use Helm.

- Start in dev with Authelia's file authentication backend and SQLite storage.
  SQLite is an embedded database, so this does not require a separate database
  server. Persist its database file on a Longhorn PVC. Dev Longhorn data is
  lost when the disposable dev cluster is destroyed.
- Linkding is the first planned client, using native OIDC with Authelia at
  `auth.dev.brodsky.club`. Do not add other app integrations until this test is
  validated.
- For production, use PostgreSQL for Authelia storage. This is the intended
  backend but is not deployed; production database provisioning and
  session-storage requirements must be addressed before promotion.
- Keep the file user database and Authelia secret values out of Git; store them
  in 1Password and synchronize them with External Secrets Operator.

The dev ExternalSecret expects these fields in the `authelia-dev` item in the
`homelab-dev` 1Password vault:

| Field | Contents |
| --- | --- |
| `users-database` | Authelia YAML user database, including the user email used by Linkding |
| `session-secret` | Random session signing secret |
| `storage-encryption-key` | Random SQLite encryption key |
| `reset-password-jwt-secret` | Random alphanumeric secret of at least 64 characters; required by Authelia even when password reset is disabled |
| `oidc-hmac-secret` | Random OIDC HMAC secret |
| `oidc-issuer-private-key.pem` | PEM-encoded RSA private key uploaded as a file attachment for signing OIDC tokens |
| `linkding-client-secret` | Raw OIDC client secret consumed by Linkding |
| `linkding-client-secret-hash` | PBKDF2-SHA512 hash of that same OIDC client secret, consumed by Authelia |

Populate every field before reconciling the dev Authelia Flux Kustomization;
the ExternalSecret health check keeps that Kustomization from becoming Ready
until the fields are available.

Generate the reset-password JWT secret and save its output in the
`reset-password-jwt-secret` field:

```shell
openssl rand -hex 32
```

Generate user password hashes with the pinned Authelia image, entering the
password at the interactive prompt rather than putting it in shell history:

```shell
docker run --rm -it authelia/authelia:4.39.28 authelia crypto hash generate argon2
```

Generate the Linkding client secret hash the same way, using the PBKDF2-SHA512
algorithm, and put the raw secret and its hash in their respective 1Password
fields:

```shell
docker run --rm -it authelia/authelia:4.39.28 authelia crypto hash generate pbkdf2 --variant sha512
```

Generate the OIDC signing key with OpenSSL and upload the PEM output as the
`oidc-issuer-private-key.pem` file attachment at the top level of the
`authelia-dev` item (not inside a named section):

```shell
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048
```

## Workflow

Initial prod-cluster setup:

```text
Provision VMs → Bootstrap Kubernetes → Install Flux → Deploy from Git
```

Ongoing development:

```text
Edit manifests → Test in dev → Update prod configuration → Merge → Flux reconciles
```

Share application configuration between environments where practical. Keep differences such as image references, hostnames, resource sizing, and storage choices in environment overlays.

Promote configuration through Git rather than copying live cluster state. Keep credentials, kubeconfigs, Terraform state, and other generated local files out of version control.
