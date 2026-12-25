# Perses

[Perses on the LAN](https://perses.lab.giobadillo.dev/) is deployed from `apps/perses.yaml` as one replica in `monitoring`, separate from Grafana. The **Homelab** project and the default **VictoriaMetrics Homelab** data source are provisioned from Git. Grafana dashboards aren't imported automatically.

- SSO: **ZITADEL** with `giovanny@lab.giobadillo.dev`. The web client uses Authorization Code + PKCE, has `/api/auth/providers/oidc/zitadel/callback` as its callback, and belongs to the **Homelab SSO** project in ZITADEL. Administrator access is granted only to that account's exact `sub` claim. Perses has no local registration or sign-in.
- HTTPS: Traefik uses the `monitoring/grafana-ingress-tls` Secret, which holds the wildcard certificate renewed by the ACME service. LAN DNS resolves `perses.lab.giobadillo.dev` to `10.0.0.10`.
- Data: Perses uses a file-based database on the `monitoring/data-perses-0` PVC (`local-path`, 2 GiB). Back up the PVC and `credentials.sops.yaml` and retain secure access to the age identity. If you lose the encryption key, you can't recover the Perses secrets.
- Plugins: on startup, the image extracts the plugins into a 512 MiB `emptyDir`. In v0.55.2 they take about 271 MiB on the Orange Pi. A lower limit can cause the pod to be `Evicted` even if it responds briefly.
- Networking: the UI is exposed only through Traefik. The network policy allows DNS, the OIDC issuer, and VictoriaMetrics in K3s. The data source proxy allows only the VictoriaMetrics hostname, and the data source uses the Prometheus-compatible API. Review the policy before adding another data source. Don't grant administrator access to untrusted users.
