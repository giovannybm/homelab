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

The HTTP telemetry APIs are internal, and Grafana retains SSO. Each backend has one replica and a `local-path` PVC, with no high availability or replication. PVC sizes don't enforce quotas with `local-path`, so monitor disk usage, especially with high-volume logs. Alloy reads the host journal and CRI files through read-only mounts, without a Kubernetes token. It stores its read positions in `/var/lib/homelab-alloy` on each node. Protect Grafana access: authorized users can query logs that may contain sensitive data.

Single-node VictoriaMetrics listens only on `victoria-metrics.monitoring.svc:8428` and writes to `data-telemetry-victoria-0`. Grafana and Perses keep their existing data source references through the Prometheus-compatible API, so their dashboards don't need reconfiguration. Historical data was imported via remote read with `vmctl`. The original `data-telemetry-prometheus-0` PVC was retained without its former StatefulSet. See commit `6085b9d` to recover its configuration.

`apps/traefik-telemetry.yaml` applies a `HelmChartConfig` to the K3s Traefik installation, and the Helm controller handles the rollout. Changes to `victoria-scrape.yaml` create a versioned ConfigMap and trigger a VictoriaMetrics rollout. For changes to Tempo, Alloy, or Grafana data sources, restart the corresponding workload after its ConfigMap has synced unless the change already triggers a rollout.

## VictoriaLogs and MikroTik syslog

Alloy sends logs to `victoria-logs.monitoring.svc:9428` through its Loki-compatible ingestion endpoint. In Grafana, use **Explore → VictoriaLogs**. The HTTP API isn't exposed on the LAN. Previous data was retained in the `data-telemetry-loki-0` PVC and wasn't imported. For recovery, see the previous configuration in commit `4a38098`.

In RouterOS, configure the remote syslog action for the `container` topic with destination **`10.0.0.10:1514/UDP`**. The receiver accepts traffic only from the LAN source `10.0.0.1`. Don't open or forward that port on the WAN. UDP doesn't encrypt traffic or guarantee delivery. Limit the rule to necessary events where possible: DNS logs may contain client IP addresses and queried domains. The receiver adds the `job="coredns-mikrotik"` field to everything the router forwards. To find CoreDNS events in Grafana, query `job:="coredns-mikrotik" AND "dns_query"`.

## DNS monitoring

VictoriaMetrics scrapes Prometheus metrics from `http://172.10.0.2:9153/metrics` every 30 seconds (`job="coredns-external"`). The external CoreDNS dashboard uses that data source for its metrics panels and VictoriaLogs for its audit panels.

The Technitium log integration has been retired. Its Grafana dashboard and data source were removed, along with dedicated LAN access to PostgreSQL. The historical database, recovery credentials, and PVC were retained. PostgreSQL still uses `monitoring/postgres-lan-tls` for TLS.
