# Servicios

- [Proxy del panel de CoreDNS](coredns-panel/README.md)
- [Grafana y observabilidad](monitoring/README.md)
- [MikroDash](mikrodash/README.md)
- [Perses](perses/README.md)
- [VictoriaLogs UI](logs-ui/README.md)
- [VictoriaMetrics UI (VMUI)](victoria-ui/README.md)
- [ZITADEL](zitadel/README.md)

Crea un directorio por servicio, por ejemplo `services/mi-servicio/`. Guarda ahí los manifiestos de Kubernetes, un `kustomization.yaml` o un chart Helm. No guardes credenciales, kubeconfigs ni manifiestos `Secret` sin cifrar; los valores en base64 no están cifrados.
