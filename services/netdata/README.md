# Netdata

[Netdata en la LAN](https://netdata.lab.giobadillo.dev/) se despliega desde `apps/netdata.yaml` en el namespace `monitoring` para monitoreo en tiempo real (1s) del nodo `orangepi3b`.

- SSO: **ZITADEL** mediante `oauth2-proxy` con Authorization Code + PKCE (`S256`), callback `/oauth2/callback`, restringido a `giovanny@lab.giobadillo.dev` (`authenticated-emails`).
- HTTPS: Traefik usa el Secret `monitoring/grafana-ingress-tls` (wildcard de la LAN).
- Configuración local: Netdata Cloud, telemetría, ML y `ebpf.plugin` están desactivados en `netdata.conf` para mantener bajo el consumo en la Orange Pi 3B y evitar contenedores privilegiados. El `DaemonSet` usa `hostPID: true`, montajes en solo lectura de `/proc` y `/sys`, y almacenamiento `dbengine` acotado en `/var/lib/homelab-netdata`.
- Red: `NetworkPolicy` permite acceso a `netdata:19999` únicamente desde `netdata-ui` (`oauth2-proxy`) y bloquea salida a internet desde el agente Netdata.
