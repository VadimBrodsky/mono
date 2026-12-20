# Tailscale dev ingress

The dev cluster installs the Tailscale Kubernetes Operator from the upstream
static manifest pinned to Tailscale `v1.104.4`. Flux decrypts the operator OAuth credentials in `dev/oauth-secret.sops.yaml`.

Store the OAuth client in the encrypted `client_id` and `client_secret` fields. The OAuth client needs
`General/Services`, `Devices/Core`, and `Keys/Auth Keys` write scopes, tagged
with `tag:k8s-operator`. The tailnet policy must permit `tag:k8s-operator` to
own `tag:k8s-operator` and `tag:k8s`; allow the intended tailnet users/devices
to reach `tag:k8s` on TCP ports 80 and 443.

The dev Traefik service serves HTTPS and redirects HTTP to HTTPS on the
tailnet. Its Tailscale hostname is `homelab-dev-orbstack`. After Flux
reconciles, use the Service's `EXTERNAL-IP` (its Tailscale IPv4 address)
for the `*.dev.brodsky.club` DNS A record. That address is reachable only
by tailnet devices. No Funnel exposure is configured.
