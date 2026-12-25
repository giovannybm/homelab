# CoreDNS panel proxy

Traefik serves `https://coredns.lab.giobadillo.dev/` with the LAN wildcard certificate. Caddy requires Basic Auth. The username is `admin`, and the password is stored in `~/.config/homelab/coredns-panel-admin-password` on the administration workstation.

Caddy connects to `http://172.10.0.3:8443` and sends `Host: coredns.lab.giobadillo.dev`, `X-Forwarded-Proto: https`, and the SOPS-protected token in `X-CoreDNS-Admin-Proxy-Token`. It doesn't forward `Authorization`. The network policy allows outbound TCP only to that destination. The connection from Caddy to the panel uses unencrypted HTTP; the MikroTik must route it internally, not over the WAN.

A `502` with valid credentials means Caddy couldn't get a response from the panel. If the TCP connection is refused or times out, verify that K3s can reach the port. The panel can validate `Host` only after the connection is established.

Caddy returns `Referrer-Policy: same-origin` so the native form sends `Origin: https://coredns.lab.giobadillo.dev` when you save changes. Caddy doesn't modify the request's `Origin` header, and the panel still validates it.

This application doesn't run CoreDNS or change internal K3s DNS.
