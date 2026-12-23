# Grafana y PostgreSQL

[Grafana en la LAN](https://grafana.lab.giobadillo.dev/) usa un pod propio y un PostgreSQL 17 dedicado con PVC `pgdata-postgres-0`. PostgreSQL almacena la configuración de Grafana; no se publica en la LAN y está limitado por NetworkPolicy al pod de Grafana.

- Usa **Sign in with ZITADEL** con `giovanny@lab.giobadillo.dev`. El administrador federado está vinculado al `sub` de ZITADEL y no al correo. Véase [SSO del homelab](../../bootstrap/sso/README.md).
- Acceso local de emergencia: `admin`. La contraseña inicial está en `~/.config/homelab/grafana-admin-password` en el equipo de administración, con permisos `0600`. Grafana solo usa esa contraseña al crear el usuario; las rotaciones posteriores se hacen en Grafana.
- Las credenciales y la clave de Grafana están cifradas con SOPS + age. Conserva respaldos del PVC y de la clave privada de age.
- Argo CD sincroniza `apps/monitoring.yaml`. Para reconstruir, prepara `namespace.yaml` y agrega `monitoring/grafana-ingress-tls` a `ACME_TLS_TARGETS`. No guardes tokens en el repo.

## Observabilidad de K3s

Abre [Homelab → K3s: nodos y pods](https://grafana.lab.giobadillo.dev/d/homelab-k3s/k3s-nodos-y-pods). En **Explore** también están las tres fuentes:

| Fuente | Qué recoge | Retención objetivo |
|---|---|---|
| Prometheus | CPU y memoria del nodo mediante Alloy, contenedores mediante kubelet/cAdvisor con TLS y RBAC, métricas de API de Kubernetes y Traefik | 7 días o 5 GB de bloques, lo que ocurra antes |
| Loki | `stdout`/`stderr` de pods y journal de systemd mediante un Alloy por nodo Linux; los logs nuevos de pods se recogen a partir del despliegue | 72 h |
| Tempo | Trazas OTLP de Traefik (muestreo al 20%) y de servicios instrumentados | 48 h |

Consultas de ejemplo: PromQL `up` o `node_memory_MemAvailable_bytes`; LogQL `{job="systemd-journal",unit="k3s.service"}` o `{job="kubernetes-pods",namespace="monitoring"}`; TraceQL `{ resource.service.name = "traefik" }`.

Kubernetes no produce trazas automáticas de todos los nodos/pods. Para una app instrumentada, define `OTEL_SERVICE_NAME`, `OTEL_EXPORTER_OTLP_ENDPOINT=http://tempo.monitoring.svc.cluster.local:4318` y `OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf` (o `:4317` y `grpc`). La NetworkPolicy autoriza OTLP a Traefik y a pods etiquetados `homelab.giobadillo.dev/otlp=enabled`. Usa instrumentación OpenTelemetry para producir spans y propagar `traceparent`; nunca envíes credenciales o cuerpos HTTP sensibles como atributos.

No hay nuevos endpoints en la LAN. Los backends son internos; Grafana conserva el SSO. Cada backend tiene una réplica y un PVC `local-path`; no hay alta disponibilidad ni replicación. Esos tamaños de PVC no son cuotas en `local-path`: vigila el disco, en especial con logs de alto volumen. La retención de Loki y Tempo es asíncrona. Alloy lee el journal y los archivos CRI del host con montajes de solo lectura, sin token de Kubernetes; sus posiciones están en `/var/lib/homelab-alloy` de cada nodo. Protege Grafana: sus usuarios autorizados pueden consultar logs que incluyan datos sensibles.

`apps/traefik-telemetry.yaml` aplica un `HelmChartConfig` al Traefik de K3s; el controlador Helm realiza el rollout. Para aplicar cambios a las configuraciones de Prometheus, Loki, Tempo, Alloy o al aprovisionamiento de fuentes de Grafana, reinicia el workload correspondiente después de sincronizar su ConfigMap.

## Conectar Technitium

Technitium aún no está conectado: hace falta la IP o URL real de la instancia. Hay dos integraciones distintas:

- **Métricas agregadas** (consultas, errores, bloqueos, caché): Prometheus consulta `/api/dashboard/metrics/text` con un token dedicado que tenga `Dashboard: View`; Grafana consulta Prometheus.
- **Registro por consulta** (dominio y cliente): la app oficial [Query Logs PostgreSQL](https://github.com/TechnitiumSoftware/DnsServer/tree/v15.6.2/Apps/QueryLogsPostgreSqlApp) escribe en una base y un usuario dedicados. Grafana debe leer esos datos con un usuario distinto de solo lectura y se debe fijar retención para no acumular registros sensibles.
