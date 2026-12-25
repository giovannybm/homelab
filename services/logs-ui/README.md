# VictoriaLogs UI

[VictoriaLogs UI en la LAN](https://logs.lab.giobadillo.dev/) se despliega desde `apps/logs-ui.yaml` en el namespace `monitoring` mediante `oauth2-proxy` delante del servicio interno `victoria-logs:9428`.

- SSO: **ZITADEL** con `giovanny@lab.giobadillo.dev`. El cliente web `logs-ui` usa Authorization Code + PKCE (`S256`), callback `/oauth2/callback`, y pertenece al proyecto **Homelab SSO**. El acceso está restringido explícitamente al correo listado en `authenticated-emails`.
- HTTPS: Traefik usa el Secret `monitoring/grafana-ingress-tls` (wildcard de la LAN). La raíz `/` redirige a `/select/vmui/`.
- Superficie expuesta: el `IngressRoute` solo publica `/select/vmui/*`, `/select/logsql/*`, `/select/active_queries` y `/oauth2/*`. Las rutas de ingesta (`/insert/*`) y administración (`/internal/*`, `/metrics`, `/flags`) no tienen ruta en Traefik y siguen siendo internas.
- Red: `NetworkPolicy` permite entrada solo desde Traefik hacia `logs-ui:4180` y salida hacia DNS, ZITADEL y `telemetry-victorialogs:9428`.
