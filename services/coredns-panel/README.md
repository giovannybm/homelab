# Proxy del panel de CoreDNS

Traefik publica `https://coredns.lab.giobadillo.dev/` con el certificado wildcard de la LAN. Caddy exige Basic Auth; el usuario es `admin` y la contraseña se guarda en `~/.config/homelab/coredns-panel-admin-password` en el equipo de administración.

El destino aún no está verificado. Hasta confirmarlo, Caddy devuelve `503` después de autenticar y la política deniega toda salida. El token está cifrado con SOPS y aún no está montado en Caddy.

Para activar el reenvío: confirma la IP privada del panel y que la Orange Pi llega al puerto HTTP `8443`; permite solo ese destino TCP en `proxy.yaml`, añade la variable `PANEL_PROXY_TOKEN` desde `coredns-panel-credentials` (clave `proxy-token`) y sustituye el `respond` por el bloque `reverse_proxy` de `Caddyfile`. No reenvíes `Authorization` al panel y no envíes el token a una IP pública por HTTP.

Esta app no ejecuta CoreDNS ni modifica el DNS interno de K3s.
