# VictoriaLogs UI

[VictoriaLogs UI on the LAN](https://logs.lab.giobadillo.dev/) is deployed from `apps/logs-ui.yaml` in the `monitoring` namespace, with `oauth2-proxy` in front of the internal `victoria-logs:9428` service.

- SSO: **ZITADEL** with `giovanny@lab.giobadillo.dev`. The `logs-ui` web client uses Authorization Code + PKCE (`S256`), has `/oauth2/callback` as its callback, and belongs to the **Homelab SSO** project. Access is restricted to the email address listed in `authenticated-emails`.
- HTTPS: Traefik uses the `monitoring/grafana-ingress-tls` Secret (the LAN wildcard certificate). The root path `/` redirects to `/select/vmui/`.
- Exposed routes: the `IngressRoute` exposes only `/select/vmui/*`, `/select/logsql/*`, `/select/active_queries`, and `/oauth2/*`. Ingestion routes (`/insert/*`) and administrative routes (`/internal/*`, `/metrics`, `/flags`) have no Traefik route and remain internal.
- Networking: the `NetworkPolicy` allows ingress only from Traefik to `logs-ui:4180` and egress to DNS, ZITADEL, and `telemetry-victorialogs:9428`.
