# VictoriaMetrics UI (VMUI)

[VMUI on the LAN](https://victoria.lab.giobadillo.dev/) is deployed from `apps/victoria-ui.yaml` in the `monitoring` namespace, with `oauth2-proxy` in front of the internal `victoria-metrics:8428` service.

- SSO: **ZITADEL** with `giovanny@lab.giobadillo.dev`. The `victoria-ui` web client uses Authorization Code + PKCE (`S256`), has `/oauth2/callback` as its callback, and belongs to the **Homelab SSO** project. Access is restricted to the email address listed in `authenticated-emails`.
- HTTPS: Traefik uses the `monitoring/grafana-ingress-tls` Secret (the LAN wildcard certificate). The root path `/` redirects to `/vmui/`.
- Exposed routes: the `IngressRoute` exposes only `/vmui/*`, `/prometheus/vmui/*`, `/oauth2/*`, and read-only query and diagnostic routes (both at `/` and under the `/prometheus/` prefix that VMUI uses by default). Write routes (`/api/v1/write`, `/api/v1/import*`, `/prometheus/api/v1/write`, `/prometheus/api/v1/import*`) and administrative routes (`/api/v1/admin/*`, `/prometheus/api/v1/admin/*`, `/internal/*`, `/snapshot/*`, `/metrics`, `/flags`) have no Traefik route and remain internal.
- Networking: the `NetworkPolicy` allows ingress only from Traefik to `victoria-ui:4180` and egress to DNS, ZITADEL, and `telemetry-victoria:8428`.
