# Apache Superset

[Superset](https://superset.lab.giobadillo.dev/) is exposed on the LAN through Traefik. It runs on Zima with PostgreSQL 17 on the RAID.
## Sign-in

Select **ZITADEL** on the Superset login page. Access is restricted to the exact ZITADEL subject of `giovanny@lab.giobadillo.dev`; Superset provisions this account with the `Alpha` and `sql_lab` roles, not `Admin`. Self-registration is disabled. The confidential client is in the **Homelab SSO** project and uses the exact callback `https://superset.lab.giobadillo.dev/oauth-authorized/zitadel`, authorization code flow, and PKCE S256. Credentials and the allowed subject are stored in `credentials.sops.yaml`.

For a ZITADEL outage or administrative work, use [Local administrator sign-in](https://superset.lab.giobadillo.dev/login/local/) as `homelab-admin`. The initial password is stored in `~/.config/homelab/superset-admin-password` (`0600`) on the administration workstation. The local form does not contact ZITADEL. When moving LAN ingress, update the ZITADEL HTTPS egress IP in `network.yaml`.

## Victoria data in Superset

Superset does not query PromQL or LogsQL natively. The `victoria-mirror` CronJob materializes two read-only Superset datasets in PostgreSQL every five minutes. The source Victoria services and their retention are unchanged.

| Connection | Dataset | Data |
|---|---|---|
| VictoriaMetrics (SQL mirror) | `public.node_metrics` | Five-minute node CPU utilization, memory used, and one-minute load samples; up to seven days |
| VictoriaLogs (SQL mirror) | `public.log_counts` | Five-minute counts grouped by job and node; up to three days; no raw messages |

The first successful fetch seeds up to 24 hours of history. Subsequent runs overlap a few buckets to update late arrivals. Use Grafana or Perses for arbitrary PromQL/LogsQL, raw logs, and live exploration. Superset connects to the analytical databases with a PostgreSQL role that can only select the mirror tables. The writer is scoped to the mirror and cannot connect to the metadata database.

## Deployment and recovery

The custom image adds the pinned PostgreSQL driver and OIDC dependencies to the official Superset image. Argo CD deploys the manifests; Zima must have the image imported into K3s before syncing. Build and load it from a checkout on Zima:

```bash
sudo docker build -t localhost/homelab/superset:6.1.0-oidc1 services/superset
sudo docker save localhost/homelab/superset:6.1.0-oidc1 \
  | sudo /usr/local/bin/k3s ctr --namespace k8s.io images import -
```

Create the `superset` namespace and bootstrap `superset/superset-ingress-tls` from the LAN wildcard certificate. Include that Secret in `ACME_TLS_TARGETS` on the renewal host. Before provisioning a fresh database, verify `/srv/storage` is mounted by UUID and create `/srv/storage/k3s/storage/superset-postgres` for UID 70. When recovering, restore the existing PostgreSQL data instead of creating an empty directory. The retained PV is `superset-zima-postgres`.

Back up the PostgreSQL metadata database and keep secure access to the SOPS age key. Preserve the Superset secret key: it encrypts database credentials in the metadata store. The SQL mirrors can be regenerated from Victoria; only the configured initial historical window is seeded automatically. Superset runs a single web replica, without Celery or Redis.
