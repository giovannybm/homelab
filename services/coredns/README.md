# CoreDNS

Instancia dedicada de **CoreDNS** (`1.15.0`) desplegada desde `apps/coredns.yaml` en el namespace `coredns`, separada del CoreDNS interno de K3s (`kube-system`).

- **DNS en la LAN:** expuesto mediante ServiceLB en `10.0.0.10:5353` (UDP y TCP, restringido a `10.0.0.0/24`) para evitar conflictos con `systemd-resolved` en el puerto 53 del nodo y con Technitium DNS en `10.0.0.1:53`. Reenvía consultas hacia `10.0.0.1` con caché de 30s.
- **Métricas:** expone `/metrics` en el puerto interno `9153` (`coredns-metrics.coredns.svc.cluster.local:9153`), scrapeado por **VictoriaMetrics** (`job="coredns"`).
- **Seguridad y red:** corre como usuario no root (`65532`), sistema de archivos en solo lectura y `NetworkPolicy` que solo permite consultas DNS desde la LAN/clúster, scrape desde `telemetry-victoria` y salida DNS únicamente hacia `10.0.0.1:53`.
