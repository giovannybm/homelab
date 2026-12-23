# Grafana y PostgreSQL

[Grafana en la LAN](https://grafana.lab.giobadillo.dev/) usa un pod propio y un PostgreSQL 17 dedicado con PVC `pgdata-postgres-0`. PostgreSQL almacena la configuración de Grafana; no se publica en la LAN y está limitado por NetworkPolicy al pod de Grafana.

- Usa **Sign in with ZITADEL** con `giovanny@lab.giobadillo.dev`. El administrador federado está vinculado al `sub` de ZITADEL y no al correo. Véase [SSO del homelab](../../bootstrap/sso/README.md).
- Acceso local de emergencia: `admin`. La contraseña inicial está en `~/.config/homelab/grafana-admin-password` en el equipo de administración, con permisos `0600`. Grafana solo usa esa contraseña al crear el usuario; las rotaciones posteriores se hacen en Grafana.
- Las credenciales y la clave de Grafana están cifradas con SOPS + age. Conserva respaldos del PVC y de la clave privada de age.
- Argo CD sincroniza `apps/monitoring.yaml`. Para reconstruir, prepara `namespace.yaml` y agrega `monitoring/grafana-ingress-tls` a `ACME_TLS_TARGETS`. No guardes tokens en el repo.

## Conectar Technitium

Este despliegue no presupone una dirección de Technitium ni recolecta datos todavía. Hay dos integraciones distintas:

- **Métricas agregadas** (consultas, errores, bloqueos, caché): Prometheus consulta `/api/dashboard/metrics/text` con un token dedicado que tenga `Dashboard: View`; Grafana consulta Prometheus.
- **Registro por consulta** (dominio y cliente): la app oficial [Query Logs PostgreSQL](https://github.com/TechnitiumSoftware/DnsServer/tree/v15.6.2/Apps/QueryLogsPostgreSqlApp) escribe en una base y un usuario dedicados. Grafana debe leer esos datos con un usuario distinto de solo lectura y se debe fijar retención para no acumular registros sensibles.
