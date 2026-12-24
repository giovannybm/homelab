# Perses

[Perses en la LAN](https://perses.lab.giobadillo.dev/) se despliega desde `apps/perses.yaml` con una réplica en `monitoring`, separada de Grafana. El proyecto **Homelab** y la fuente predeterminada **VictoriaMetrics Homelab** están aprovisionados desde Git. Los dashboards de Grafana no se importan automáticamente.

- SSO: **ZITADEL** con `giovanny@lab.giobadillo.dev`. El cliente web usa Authorization Code + PKCE, callback `/api/auth/providers/oidc/zitadel/callback`, y pertenece al proyecto de ZITADEL **Homelab SSO**. El rol de administración se concede al `sub` exacto de esa cuenta; no hay registro ni login local en Perses.
- HTTPS: Traefik usa el Secret `monitoring/grafana-ingress-tls`, que contiene el wildcard y se renueva mediante el servicio ACME. El DNS LAN apunta `perses.lab.giobadillo.dev` a `10.0.0.10`.
- Datos: Perses usa la base de archivos del PVC `monitoring/data-perses-0` (`local-path`, 2 GiB). Respalda el PVC y `credentials.sops.yaml` con acceso seguro a la identidad age; perder la clave de cifrado invalida los secretos de Perses.
- Plugins: la imagen los descomprime al arrancar en un `emptyDir` de 512 MiB. En v0.55.2 ocupan aproximadamente 271 MiB en la Orange Pi; un límite inferior puede causar expulsiones (`Evicted`) aunque el pod llegue a responder brevemente.
- Red: la interfaz solo se publica vía Traefik. La política de red permite DNS, el emisor de OIDC y VictoriaMetrics en K3s. El proxy de fuentes solo permite el hostname de VictoriaMetrics; la fuente usa la API compatible con Prometheus. Agregar otra fuente requiere revisar la política. No otorgues permisos de administración a usuarios no confiables.
