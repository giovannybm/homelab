# Apache Superset

[Superset](https://superset.lab.giobadillo.dev/) is exposed on the LAN through Traefik. It runs on Zima with PostgreSQL 17 on the RAID. The local administrator is `homelab-admin`; the initial password is stored in `~/.config/homelab/superset-admin-password` (`0600`) on the administration workstation. Self-registration is disabled. This app is not yet integrated with ZITADEL.

## Victoria data in Superset

Superset does not query PromQL or LogsQL natively. The `victoria-mirror` CronJob materializes two read-only Superset datasets in PostgreSQL every five minutes. The source Victoria services and their retention are unchanged.

| Connection | Dataset | Data |
|---|---|---|
| VictoriaMetrics (SQL mirror) | `public.node_metrics` | Five-minute node CPU utilization, memory used, and one-minute load samples; up to seven days |
| VictoriaLogs (SQL mirror) | `public.log_counts` | Five-minute counts grouped by job and node; up to three days; no raw messages |

The first successful fetch seeds up to 24 hours of history. Subsequent runs overlap a few buckets to update late arrivals. Use Grafana or Perses for arbitrary PromQL/LogsQL, raw logs, and live exploration. Superset connects to the analytical databases with a PostgreSQL role that can only select the mirror tables. The writer is scoped to the mirror and cannot connect to the metadata database.

## Deployment and recovery

The custom image adds a pinned PostgreSQL driver to the official Superset image. Argo CD deploys the manifests; Zima must have the image imported into K3s before syncing. Build and load it from a checkout on Zima:

```bash
sudo docker build -t localhost/homelab/superset:6.1.0-pg29 services/superset
sudo docker save localhost/homelab/superset:6.1.0-pg29 \
  | sudo /usr/local/bin/k3s ctr --namespace k8s.io images import -
```

Create the `superset` namespace and bootstrap `superset/superset-ingress-tls` from the LAN wildcard certificate. Include that Secret in `ACME_TLS_TARGETS` on the renewal host. Before provisioning a fresh database, verify `/srv/storage` is mounted by UUID and create `/srv/storage/k3s/storage/superset-postgres` for UID 70. When recovering, restore the existing PostgreSQL data instead of creating an empty directory. The retained PV is `superset-zima-postgres`.

Back up the PostgreSQL metadata database and keep secure access to the SOPS age key. Preserve the Superset secret key: it encrypts database credentials in the metadata store. The SQL mirrors can be regenerated from Victoria; only the configured initial historical window is seeded automatically. Superset runs a single web replica, without Celery or Redis.
