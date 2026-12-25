# Proxy del panel de CoreDNS

Traefik publica `https://coredns.lab.giobadillo.dev/` con el certificado wildcard de la LAN. Caddy exige Basic Auth; el usuario es `admin` y la contraseña se guarda en `~/.config/homelab/coredns-panel-admin-password` en el equipo de administración.

Caddy conecta a `http://172.10.0.3:8443` y envía `Host: coredns.lab.giobadillo.dev`, `X-Forwarded-Proto: https` y el token protegido con SOPS en `X-CoreDNS-Admin-Proxy-Token`. No reenvía `Authorization`. La política de red permite salida solo a ese destino TCP. El tramo Caddy → panel usa HTTP sin cifrar; el MikroTik debe enrutar ese destino internamente, no por la WAN.

Un `502` con credenciales válidas indica que Caddy no pudo obtener respuesta del panel. Si la conexión TCP se rechaza o expira, comprueba que el puerto esté accesible desde K3s: el panel solo puede validar `Host` una vez establecida la conexión.

Caddy devuelve `Referrer-Policy: same-origin` para que el formulario nativo envíe `Origin: https://coredns.lab.giobadillo.dev` al guardar. No se modifica la cabecera `Origin` de las peticiones y el panel mantiene su validación de origen.

Esta app no ejecuta CoreDNS ni modifica el DNS interno de K3s.
