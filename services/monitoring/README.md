# Grafana y PostgreSQL

[Grafana en la LAN](https://grafana.lab.giobadillo.dev/) usa un pod propio y un PostgreSQL 17 dedicado con PVC `pgdata-postgres-0`. PostgreSQL almacena la configuración de Grafana. El servicio interno de Grafana sigue limitado por NetworkPolicy; el único acceso desde la LAN se reserva a Technitium para su propia base.

- Usa **Sign in with ZITADEL** con `giovanny@lab.giobadillo.dev`. El administrador federado está vinculado al `sub` de ZITADEL y no al correo. Véase [SSO del homelab](../../bootstrap/sso/README.md).
- Acceso local de emergencia: `admin`. La contraseña inicial está en `~/.config/homelab/grafana-admin-password` en el equipo de administración, con permisos `0600`. Grafana solo usa esa contraseña al crear el usuario; las rotaciones posteriores se hacen en Grafana.
- Las credenciales y la clave de Grafana están cifradas con SOPS + age. Conserva respaldos del PVC y de la clave privada de age.
- Argo CD sincroniza `apps/monitoring.yaml`. Para reconstruir, prepara `namespace.yaml` y agrega `monitoring/grafana-ingress-tls` a `ACME_TLS_TARGETS`. No guardes tokens en el repo.

## Observabilidad de K3s

En Grafana, abre la carpeta **Homelab**:

- [K3s: detalle de nodos](https://grafana.lab.giobadillo.dev/d/homelab-nodes): CPU por núcleo y frecuencia, RAM/swap, presión PSI, red por interfaz, temperatura, ventilador y disco.
- [K3s: detalle de pods](https://grafana.lab.giobadillo.dev/d/homelab-pods): filtros de nodo, namespace y pod para CPU, memoria, red, límites, reinicios y estado de Kubernetes.
- [K3s: nodos y pods](https://grafana.lab.giobadillo.dev/d/homelab-k3s/k3s-nodos-y-pods): vista general con métricas y logs.

El dashboard se refresca cada 30 s. Los sensores y la presión dependen del hardware y del kernel; una ausencia de datos no equivale a cero. Para evitar confundir el tráfico de Alloy con el tráfico del host, el sidecar lee los contadores reales de `/sys/class/net` y omite loopback y las interfaces efímeras más comunes. El panel de espacio de disco muestra únicamente el filesystem que aloja `/var/lib/homelab-alloy`, no las cuotas de PVC. El tráfico de un pod es de su espacio de red; no se atribuye individualmente a cada contenedor.

En **Explore** también están las tres fuentes:

| Fuente | Qué recoge | Retención objetivo |
|---|---|---|
| VictoriaMetrics | Hardware del nodo mediante Alloy (remote write), uso de contenedores mediante kubelet/cAdvisor con TLS y RBAC, estado de pods mediante kube-state-metrics, métricas de API de Kubernetes y Traefik | 7 días |
| Loki | `stdout`/`stderr` de pods y journal de systemd mediante un Alloy por nodo Linux; los logs nuevos de pods se recogen a partir del despliegue | 72 h |
| Tempo | Trazas OTLP de Traefik (muestreo al 20%) y de servicios instrumentados | 48 h |

Consultas de ejemplo: PromQL `up` o `node_memory_MemAvailable_bytes`; LogQL `{job="systemd-journal",unit="k3s.service"}` o `{job="kubernetes-pods",namespace="monitoring"}`; TraceQL `{ resource.service.name = "traefik" }`.

Kubernetes no produce trazas automáticas de todos los nodos/pods. Para una app instrumentada, define `OTEL_SERVICE_NAME`, `OTEL_EXPORTER_OTLP_ENDPOINT=http://tempo.monitoring.svc.cluster.local:4318` y `OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf` (o `:4317` y `grpc`). La NetworkPolicy autoriza OTLP a Traefik y a pods etiquetados `homelab.giobadillo.dev/otlp=enabled`. Usa instrumentación OpenTelemetry para producir spans y propagar `traceparent`; nunca envíes credenciales o cuerpos HTTP sensibles como atributos.

Los backends de telemetría son internos; Grafana conserva el SSO. Cada backend tiene una réplica y un PVC `local-path`; no hay alta disponibilidad ni replicación. Esos tamaños de PVC no son cuotas en `local-path`: vigila el disco, en especial con logs de alto volumen. La retención de Loki y Tempo es asíncrona. Alloy lee el journal y los archivos CRI del host con montajes de solo lectura, sin token de Kubernetes; sus posiciones están en `/var/lib/homelab-alloy` de cada nodo. Protege Grafana: sus usuarios autorizados pueden consultar logs que incluyan datos sensibles.

VictoriaMetrics single-node escucha solo en `victoria-metrics.monitoring.svc:8428` y escribe en `data-telemetry-victoria-0`. Grafana y Perses conservan las referencias anteriores de sus fuentes (API compatible con Prometheus), por lo que sus dashboards no necesitan reconfigurarse. El historial se importó por remote read con `vmctl`; se conservó el PVC original `data-telemetry-prometheus-0` sin el StatefulSet anterior. Para recuperar su configuración, consulta el commit `6085b9d`.

`apps/traefik-telemetry.yaml` aplica un `HelmChartConfig` al Traefik de K3s; el controlador Helm realiza el rollout. Los cambios en `victoria-scrape.yaml` crean un ConfigMap versionado y provocan un rollout de VictoriaMetrics. Para cambios en Loki, Tempo, Alloy o en fuentes de Grafana, reinicia el workload correspondiente cuando su ConfigMap ya se haya sincronizado.

## Conectar Technitium

Para registrar consultas desde Technitium (`10.0.0.1`), instala su app oficial [Query Logs PostgreSQL](https://github.com/TechnitiumSoftware/DnsServer/tree/v15.6.2/Apps/QueryLogsPostgreSqlApp). Configura `databaseName` por separado, pues la app agrega ese valor a la cadena:

```json
{
  "enableLogging": true,
  "maxQueueSize": 10000,
  "maxLogDays": 7,
  "maxLogRecords": 0,
  "databaseName": "technitium",
  "connectionString": "Host=postgres.lab.giobadillo.dev;Port=5432;Username=technitium;Password=REEMPLAZAR;SSL Mode=VerifyFull;"
}
```

La contraseña está solo en el equipo de administración (`~/.config/homelab/technitium-postgres-password`, `0600`). El DNS LAN apunta `postgres.lab.giobadillo.dev` a `10.0.0.10`; no uses la IP como `Host` con `VerifyFull` porque el certificado valida el nombre DNS. K3s ServiceLB y NetworkPolicy limitan el origen a `10.0.0.1/32`. PostgreSQL exige TLS y SCRAM para esa IP y solo permite el par base/usuario `technitium`. No configures reenvío del puerto en el router.

El certificado depende del destino ACME `monitoring/postgres-lan-tls`. El script de renovación recarga PostgreSQL sin reiniciarlo al detectar un cambio; para una instalación nueva crea el Secret antes de desplegar el StatefulSet. La base y los roles se aprovisionaron en el PVC existente y no se recrean si se inicia sin restaurar el respaldo.

En Grafana, [Homelab → Technitium: actividad DNS](https://grafana.lab.giobadillo.dev/d/homelab-technitium-dns) muestra volumen, bloqueos, códigos DNS, latencia recursiva p95 y los dominios más consultados o bloqueados, según la retención de Query Logs. La fuente **Technitium DNS** usa TLS y un usuario interno `grafana_technitium` con `SELECT` solo de `timestamp`, `response_type`, `response_rtt`, `rcode` y `qname` en `public.dns_logs`; no permite ver IPs de clientes ni respuestas. Si se recrea la tabla o se restaura sin los roles, repón ese permiso y la credencial SOPS `technitium-read-password` antes de usar el dashboard. Los nombres DNS pueden ser sensibles; limita el acceso a Grafana. Las métricas nativas (incluida disponibilidad del servidor) son otra integración, no un dato que este panel infiera de los logs.
