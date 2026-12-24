# Grafana y PostgreSQL

[Grafana en la LAN](https://grafana.lab.giobadillo.dev/) usa un pod propio y un PostgreSQL 17 dedicado con PVC `pgdata-postgres-0`. PostgreSQL almacena la configuración de Grafana. Grafana se publica por HTTPS y PostgreSQL permanece interno, limitado por NetworkPolicy.

- Usa **Sign in with ZITADEL** con `giovanny@lab.giobadillo.dev`. El administrador federado está vinculado al `sub` de ZITADEL y no al correo. Véase [SSO del homelab](../../bootstrap/sso/README.md).
- Acceso local de emergencia: `admin`. La contraseña inicial está en `~/.config/homelab/grafana-admin-password` en el equipo de administración, con permisos `0600`. Grafana solo usa esa contraseña al crear el usuario; las rotaciones posteriores se hacen en Grafana.
- Las credenciales y la clave de Grafana están cifradas con SOPS + age. Conserva respaldos del PVC y de la clave privada de age.
- Argo CD sincroniza `apps/monitoring.yaml`. Para reconstruir, prepara `namespace.yaml` y agrega `monitoring/grafana-ingress-tls` a `ACME_TLS_TARGETS`. No guardes tokens en el repo.

## Observabilidad de K3s

En Grafana, abre la carpeta **Homelab**:

- [CoreDNS externo: actividad DNS](https://grafana.lab.giobadillo.dev/d/homelab-coredns): disponibilidad del endpoint, consultas, códigos de respuesta, latencia p95 y caché.

- [K3s: detalle de nodos](https://grafana.lab.giobadillo.dev/d/homelab-nodes): CPU por núcleo y frecuencia, RAM/swap, presión PSI, red por interfaz, temperatura, ventilador y disco.
- [K3s: detalle de pods](https://grafana.lab.giobadillo.dev/d/homelab-pods): filtros de nodo, namespace y pod para CPU, memoria, red, límites, reinicios y estado de Kubernetes.
- [K3s: nodos y pods](https://grafana.lab.giobadillo.dev/d/homelab-k3s/k3s-nodos-y-pods): vista general con métricas y logs.

El dashboard se refresca cada 30 s. Los sensores y la presión dependen del hardware y del kernel; una ausencia de datos no equivale a cero. Para evitar confundir el tráfico de Alloy con el tráfico del host, el sidecar lee los contadores reales de `/sys/class/net` y omite loopback y las interfaces efímeras más comunes. El panel de espacio de disco muestra únicamente el filesystem que aloja `/var/lib/homelab-alloy`, no las cuotas de PVC. El tráfico de un pod es de su espacio de red; no se atribuye individualmente a cada contenedor.

En **Explore** también están las tres fuentes:

| Fuente | Qué recoge | Retención objetivo |
|---|---|---|
| VictoriaMetrics | Hardware del nodo mediante Alloy (remote write), uso de contenedores mediante kubelet/cAdvisor con TLS y RBAC, estado de pods mediante kube-state-metrics, métricas de API de Kubernetes y Traefik | 7 días |
| VictoriaLogs | `stdout`/`stderr` de pods, journal de systemd y syslog del MikroTik | 3 días |
| Tempo | Trazas OTLP de Traefik (muestreo al 20%) y trazas OTLP o Zipkin v2 de servicios instrumentados | 48 h |

Consultas de ejemplo: PromQL `up` o `node_memory_MemAvailable_bytes`; LogsQL `job:="systemd-journal" AND unit:="k3s.service"` o `job:="kubernetes-pods" AND namespace:="monitoring"`; TraceQL `{ resource.service.name = "traefik" }`.

Kubernetes no produce trazas automáticas de todos los nodos/pods. Para una app instrumentada, define `OTEL_SERVICE_NAME`, `OTEL_EXPORTER_OTLP_ENDPOINT=http://tempo.monitoring.svc.cluster.local:4318` y `OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf` (o `:4317` y `grpc`). La NetworkPolicy autoriza OTLP a Traefik y a pods etiquetados `homelab.giobadillo.dev/otlp=enabled`. Usa instrumentación OpenTelemetry para producir spans y propagar `traceparent`; nunca envíes credenciales o cuerpos HTTP sensibles como atributos.

Para un exportador Zipkin v2, configura `http://tempo.monitoring.svc.cluster.local:9411/api/v2/spans` y añade `homelab.giobadillo.dev/zipkin: enabled` a `spec.template.metadata.labels` del workload emisor. El puerto es interno, usa HTTP sin autenticación propia y su acceso está limitado por NetworkPolicy. Consulta las trazas en Grafana → Explore → Tempo; no se necesita un servidor Zipkin aparte.

Las APIs HTTP de telemetría son internas; Grafana conserva el SSO. Cada backend tiene una réplica y un PVC `local-path`; no hay alta disponibilidad ni replicación. Esos tamaños de PVC no son cuotas en `local-path`: vigila el disco, en especial con logs de alto volumen. Alloy lee el journal y los archivos CRI del host con montajes de solo lectura, sin token de Kubernetes; sus posiciones están en `/var/lib/homelab-alloy` de cada nodo. Protege Grafana: sus usuarios autorizados pueden consultar logs que incluyan datos sensibles.

VictoriaMetrics single-node escucha solo en `victoria-metrics.monitoring.svc:8428` y escribe en `data-telemetry-victoria-0`. Grafana y Perses conservan las referencias anteriores de sus fuentes (API compatible con Prometheus), por lo que sus dashboards no necesitan reconfigurarse. El historial se importó por remote read con `vmctl`; se conservó el PVC original `data-telemetry-prometheus-0` sin el StatefulSet anterior. Para recuperar su configuración, consulta el commit `6085b9d`.

`apps/traefik-telemetry.yaml` aplica un `HelmChartConfig` al Traefik de K3s; el controlador Helm realiza el rollout. Los cambios en `victoria-scrape.yaml` crean un ConfigMap versionado y provocan un rollout de VictoriaMetrics. Para cambios en Tempo, Alloy o en fuentes de Grafana, reinicia el workload correspondiente cuando su ConfigMap ya se haya sincronizado, salvo que el cambio ya provoque un rollout.

## VictoriaLogs y syslog del MikroTik

Alloy envía los logs a `victoria-logs.monitoring.svc:9428` mediante su endpoint de ingestión compatible con Loki. En Grafana usa **Explore → VictoriaLogs**; la API HTTP no se publica en la LAN. Los datos anteriores se conservaron en el PVC `data-telemetry-loki-0` y no se importaron. Para recuperación, la configuración anterior está en `4a38098`.

En RouterOS configura la acción remota de syslog para el tópico `container` con destino **`10.0.0.10:1514/UDP`**. El receptor solo permite el origen LAN `10.0.0.1`; no abras ni reenvíes ese puerto en la WAN. UDP no cifra ni garantiza la entrega. Limita la regla a los eventos necesarios cuando sea posible: los logs DNS pueden incluir IPs de clientes y dominios consultados. El receptor agrega el campo `job="coredns-mikrotik"` a todo lo que el router reenvíe. Para los eventos de CoreDNS, consulta `job:="coredns-mikrotik" AND "dns_query"` en Grafana.

## Monitorización de DNS

VictoriaMetrics obtiene las métricas Prometheus de `http://172.20.0.2:9153/metrics` cada 30 s (`job="coredns-external"`). El CoreDNS dedicado a K3s conserva su scrape independiente (`job="coredns"`). El dashboard externo usa la fuente existente de VictoriaMetrics y no muestra logs ni dominios consultados.

La integración de logs de Technitium está retirada: se eliminan su dashboard y su fuente de Grafana, además del acceso LAN dedicado a PostgreSQL. Se conservan la base histórica, las credenciales de recuperación y el PVC. PostgreSQL sigue usando `monitoring/postgres-lan-tls` para TLS.
