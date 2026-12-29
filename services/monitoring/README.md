# Grafana and PostgreSQL

[Grafana on the LAN](https://grafana.lab.giobadillo.dev/) and its dedicated PostgreSQL 17 instance run on Zima. PostgreSQL stores the Grafana configuration on the retained `grafana-zima-postgres` PVC, backed by `/srv/storage/k3s/storage/monitoring-postgres-data` on the RAID. Grafana is exposed over HTTPS, while PostgreSQL stays internal and is restricted by a NetworkPolicy.

- Use **Sign in with ZITADEL** with `giovanny@lab.giobadillo.dev`. The federated administrator is linked to the ZITADEL `sub` claim, not the email address. See [Homelab SSO](../../bootstrap/sso/README.md).
- Local emergency access: `admin`. The initial password is stored in `~/.config/homelab/grafana-admin-password` on the administration workstation, with permissions `0600`. Grafana uses that password only when creating the user. Rotate it in Grafana afterward.
- SOPS and age encrypt the credentials and the Grafana key. Keep backups of the PVC and the private age key.
- Argo CD syncs `apps/monitoring.yaml`. To rebuild, prepare `namespace.yaml` and add `monitoring/grafana-ingress-tls` to `ACME_TLS_TARGETS`. Don't store tokens in the repository.

The verified cutover dump (including the historical Technitium database) is in Zima's root-only `/srv/storage/migration-staging/grafana-postgres-cutover-OgUB7jb7/`. The original Orange Pi PVC `pgdata-postgres-0` was retained; it is not current after cutover. Reconcile newer writes before failing back, and never run both copies behind the same `postgres` Service.

## K3s observability

In Grafana, open the **Homelab** folder:

- [External CoreDNS: DNS activity](https://grafana.lab.giobadillo.dev/d/homelab-coredns): DNS audit logs, top queried and blocked domains, and metrics for query rates, response codes, p95 latency, and cache hits.
- [K3s: Node details](https://grafana.lab.giobadillo.dev/d/homelab-nodes): per-core CPU usage and frequency, RAM and swap, PSI, per-interface network traffic, temperature, fan, and disk metrics.
- [K3s: Pod details](https://grafana.lab.giobadillo.dev/d/homelab-pods): node, namespace, and pod filters for CPU, memory, network traffic, resource limits, restarts, and Kubernetes status.
- [K3s: Nodes and pods](https://grafana.lab.giobadillo.dev/d/homelab-k3s): overview of node and pod metrics and logs.

The dashboards refresh every 30 seconds. Sensors and pressure metrics depend on the hardware and kernel; missing data doesn't mean zero. To avoid confusing Alloy traffic with host traffic, the sidecar reads the actual counters from `/sys/class/net` and skips loopback and the most common ephemeral interfaces. The disk space panel shows only the filesystem that contains `/var/lib/homelab-alloy`, not PVC quotas. Pod traffic is measured per network namespace, not per container.

**Explore** also provides these three data sources:

| Data source | What it collects | Target retention |
|---|---|---|
| VictoriaMetrics | Node hardware metrics from Alloy (remote write), container usage from kubelet/cAdvisor with TLS and RBAC, pod status from kube-state-metrics, and Kubernetes API and Traefik metrics | 7 days |
| VictoriaLogs | Pod `stdout`/`stderr`, the systemd journal, and MikroTik syslog | 3 days |
| Tempo | Traefik OTLP traces (20% sampling) and OTLP or Zipkin v2 traces from instrumented services | 48 h |

Example queries: PromQL `up` or `node_memory_MemAvailable_bytes`; LogsQL `job:="systemd-journal" AND unit:="k3s.service"` or `job:="kubernetes-pods" AND namespace:="monitoring"`; TraceQL `{ resource.service.name = "traefik" }`.

Kubernetes doesn't automatically generate traces for every node or pod. For an instrumented application, set `OTEL_SERVICE_NAME`, `OTEL_EXPORTER_OTLP_ENDPOINT=http://tempo.monitoring.svc.cluster.local:4318`, and `OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf` (or use port `4317` and `grpc`). The NetworkPolicy allows Traefik and pods labeled `homelab.giobadillo.dev/otlp=enabled` to send OTLP traffic. Use OpenTelemetry instrumentation to create spans and propagate `traceparent`. Never send credentials or sensitive HTTP bodies as attributes.

For a Zipkin v2 exporter, configure `http://tempo.monitoring.svc.cluster.local:9411/api/v2/spans` and add `homelab.giobadillo.dev/zipkin: enabled` to `spec.template.metadata.labels` on the workload sending traces. The port is internal and uses HTTP without built-in authentication. A NetworkPolicy restricts access. View traces in **Grafana → Explore → Tempo**; you don't need a separate Zipkin server.

The HTTP query APIs are internal, and Grafana retains SSO. VictoriaMetrics, VictoriaLogs, and Tempo each run a single replica on Zima with retained local volumes on the RAID, under `/srv/storage/k3s/storage`. There is no high availability or replication. The PVC sizes are not quotas; monitor disk usage, especially with high-volume logs. Alloy reads the host journal and CRI files through read-only mounts, without a Kubernetes token. It stores its read positions in `/var/lib/homelab-alloy` on each node. Protect Grafana access: authorized users can query logs that may contain sensitive data.

Single-node VictoriaMetrics listens only on `victoria-metrics.monitoring.svc:8428` and writes to `zima-victoriametrics-data`. Grafana and Perses keep their existing data source references through the Prometheus-compatible API, so their dashboards don't need reconfiguration. Historical data was imported via remote read with `vmctl`. The original `data-telemetry-prometheus-0` PVC was retained without its former StatefulSet. See commit `6085b9d` to recover its configuration.

`apps/traefik-telemetry.yaml` applies a `HelmChartConfig` to the K3s Traefik installation, and the Helm controller handles the rollout. Changes to `victoria-scrape.yaml` create a versioned ConfigMap and trigger a VictoriaMetrics rollout. For changes to Tempo, Alloy, or Grafana data sources, restart the corresponding workload after its ConfigMap has synced unless the change already triggers a rollout.

### Telemetry cutover backups

| Backend | Active PVC on Zima | Original PVC on Orange Pi | Backup directory on Zima |
|---|---|---|---|
| VictoriaMetrics | `zima-victoriametrics-data` | `data-telemetry-victoria-0` | `victoriametrics-cutover-jODONJXT` |
| VictoriaLogs | `zima-victorialogs-data` | `data-telemetry-victorialogs-0` | `victorialogs-cutover-vJ9jUpbf` |
| Tempo | `zima-tempo-data` | `data-telemetry-tempo-0` | `tempo-cutover-qY2HcFlV` |

Each root-only directory under `/srv/storage/migration-staging/` contains a verified offline archive and the source StatefulSet. The original PVCs are retained and are not current after cutover. Reconcile recent data before failing back, and never start both copies behind the same Service.

## VictoriaLogs and MikroTik syslog

Alloy sends logs to `victoria-logs.monitoring.svc:9428` through its Loki-compatible ingestion endpoint. In Grafana, use **Explore → VictoriaLogs**. The HTTP API isn't exposed on the LAN. Previous data was retained in the `data-telemetry-loki-0` PVC and wasn't imported. For recovery, see the previous configuration in commit `4a38098`.

The RouterOS remote syslog destination stays at **`10.0.0.10:1514/UDP`**. An NGINX stream relay on the Orange Pi accepts syslog only from `10.0.0.1` and forwards it to VictoriaLogs on Zima. The relay also keeps `10.0.0.10:9428/TCP` for the existing allowlisted LAN senders (`10.0.0.1` and `172.10.0.2`). Alloy and Grafana use the internal service and do not go through the relay. Restart `deployment/victoria-logs-lan-relay` after changes to the relay ConfigMap.

Do not open or forward these LAN ports on the WAN. UDP doesn't encrypt traffic or guarantee delivery. Limit the RouterOS rule to necessary events: DNS logs may contain client IP addresses and queried domains. The receiver adds the `job="coredns-mikrotik"` field. To find CoreDNS events in Grafana, query `job:="coredns-mikrotik" AND "dns_query"`.

## DNS monitoring

VictoriaMetrics scrapes Prometheus metrics from `http://172.10.0.2:9153/metrics` every 30 seconds (`job="coredns-external"`). The external CoreDNS dashboard uses VictoriaMetrics for live rates and selected-range totals (requests, response codes, and blocks), independently of audit log delivery. Blocked requests can also appear in the response-code totals. VictoriaLogs is used only for unique client IPs, rankings by domain and client IP, and the latest 100 audit events. Those panels are limited to available audit logs and may cover a shorter history than the traffic totals.

The Technitium log integration has been retired. Its Grafana dashboard and data source were removed, along with dedicated LAN access to PostgreSQL. The historical database, recovery credentials, and PVC were retained. PostgreSQL still uses `monitoring/postgres-lan-tls` for TLS.
