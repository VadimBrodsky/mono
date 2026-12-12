# Observability

Dev-only observability stack composed from pinned container images (no Helm): Prometheus, Alertmanager, Loki, Tempo, Grafana, Grafana Alloy, node-exporter, and kube-state-metrics.

- **Grafana:** Exposed privately at `grafana.dev.brodsky.club` via the dev Traefik/Tailscale path (point DNS to the dev Tailscale IPv4; no public exposure or Funnel). Provisions Prometheus and Loki data sources plus the Cupdate dashboard (`overlays/dev/cupdate.json`).
- **Metrics:** Prometheus scrapes the API server, kubelet/cAdvisor, node-exporter, kube-state-metrics, and pods annotated with `prometheus.io/scrape: "true"` (optional `prometheus.io/path`, `prometheus.io/port`). 7-day retention on a 1536 Mi `local-path` PVC.
- **Logs:** Alloy tails container logs across all namespaces via the Kubernetes API and pushes to single-binary Loki (TSDB v13, filesystem storage, 7-day retention on a 2 Gi `local-path` PVC).
- **Traces:** Tempo accepts OTLP/gRPC at `tempo.observability.svc.cluster.local:4317` (used by Cupdate) with 24-hour local retention on a 2 Gi `local-path` PVC. Tempo is not yet provisioned as a Grafana data source.

All five StatefulSets patch `storageClassName` to `local-path` in `overlays/dev/`. Retention is time-based, not disk-capped—monitor disk usage on the dev node.

## 1Password Secrets (`homelab-dev`)

Synced via `onepassword-homelab-dev` before Flux marks `observability` Ready:

| 1Password item | Field | Target Secret / key |
| --- | --- | --- |
| `observability-grafana` | `credential` | `grafana-admin` / `password` |
| `observability-pushover` | `user-key` | `alertmanager-pushover` / `user-key` |
| `observability-pushover` | `app-token` | `alertmanager-pushover` / `app-token` |

Grafana requires `grafana-admin` to start; Alertmanager starts without Pushover credentials (optional mount) but cannot send alerts until they sync.
