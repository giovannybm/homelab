# VictoriaMetrics UI (VMUI)

[VMUI en la LAN](https://victoria.lab.giobadillo.dev/) se despliega desde `apps/victoria-ui.yaml` en el namespace `monitoring` mediante `oauth2-proxy` delante del servicio interno `victoria-metrics:8428`.

- SSO: **ZITADEL** con `giovanny@lab.giobadillo.dev`. El cliente web `victoria-ui` usa Authorization Code + PKCE (`S256`), callback `/oauth2/callback`, y pertenece al proyecto **Homelab SSO**. El acceso está restringido explícitamente al correo listado en `authenticated-emails`.
- HTTPS: Traefik usa el Secret `monitoring/grafana-ingress-tls` (wildcard de la LAN). La raíz `/` redirige a `/vmui/`.
- Superficie expuesta: el `IngressRoute` solo publica `/vmui/*`, `/oauth2/*` y las rutas de consulta y diagnóstico de solo lectura (`/api/v1/query*`, `/api/v1/series`, `/api/v1/labels`, `/api/v1/label/*`, `/api/v1/metadata`, `/api/v1/rules`, `/api/v1/alerts`, `/api/v1/targets`, `/api/v1/status/*`, y utilidades de depuración de VMUI). Las rutas de escritura (`/api/v1/write`, `/api/v1/import*`) y administración (`/api/v1/admin/*`, `/internal/*`, `/snapshot/*`, `/metrics`, `/flags`) no tienen ruta en Traefik y siguen siendo internas.
- Red: `NetworkPolicy` permite entrada solo desde Traefik hacia `victoria-ui:4180` y salida hacia DNS, ZITADEL y `telemetry-victoria:8428`.
