# Services

- [CoreDNS panel proxy](coredns-panel/README.md)
- [Forgejo](forgejo/README.md)
- [Grafana and observability](monitoring/README.md)
- [MikroDash](mikrodash/README.md)
- [Perses](perses/README.md)
- [VictoriaLogs UI](logs-ui/README.md)
- [VictoriaMetrics UI (VMUI)](victoria-ui/README.md)
- [ZITADEL](zitadel/README.md)

Create one directory per service, for example `services/my-service/`. Put the Kubernetes manifests, a `kustomization.yaml`, or a Helm chart there. Don't commit credentials, kubeconfigs, or unencrypted `Secret` manifests; Base64 encoding isn't encryption.
