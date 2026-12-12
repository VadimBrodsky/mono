# Homelab TODO

## Production readiness

- [x] Provision Proxmox VMs, bootstrap Kubernetes, and install Flux.
- [x] Configure Talos Layer 2 API VIP (`192.168.4.4`) and kube-vip Service LoadBalancer (`192.168.4.5`).
- [ ] Test Kubernetes API VIP and kube-vip failover.
- [x] Install cert-manager and issue the production `*.brodsky.club` wildcard certificate.
- [x] Enable HTTPS on the prod Gateway with managed certificates.
- [ ] Configure global HTTP-to-HTTPS redirection on the prod Gateway (currently only per-app on `sync`, `kitchenspeaker`, and `stremio`).
- [ ] Configure HSTS deliberately in prod only (and remove premature `includeSubDomains; preload` from app bases that leak into dev).
- [ ] Verify HTTP/2, WebSockets, and validated backend TLS to Proxmox, PBS, Unraid, UniFi, and Syncthing; plan certificate rotation.
- [ ] Verify KitchenSpeaker route and migrate remaining LAN routes (Portainer, Stremio when healthy); remove `whoami` smoke test when no longer needed.
- [ ] Promote Authelia to prod (on PostgreSQL) and protect admin UIs (`longhorn.brodsky.club`, `radar.brodsky.club`, `radar.dev.brodsky.club`).
- [ ] Configure off-host backups for prod CloudNativePG (`apps-db`) and Longhorn volumes; review PVC `reclaimPolicy` (`Delete` → `Retain`).
- [ ] Deploy prod observability/alerting and document upgrade and rollback procedures.
