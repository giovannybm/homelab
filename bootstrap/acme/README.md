# Certificado público para Argo CD en la LAN

Let’s Encrypt valida el subdominio mediante un TXT en Cloudflare (DNS‑01). No hace falta un registro A/AAAA público ni abrir puertos WAN. Configura tu DNS local para que el subdominio resuelva a `10.0.0.10` dentro de la red, o usa `/etc/hosts` si solo lo necesitas en un equipo. No actives un proxy público de Cloudflare para esta ruta.

## Instalar en el nodo Debian

Instala `certbot` y `python3-certbot-dns-cloudflare` con APT. Copia estos archivos al nodo:

| Archivo del repo | Destino | Permisos |
| --- | --- | --- |
| `renew-argocd-cert.sh` | `/usr/local/sbin/renew-argocd-cert` | `0755` |
| `homelab-acme.service` | `/etc/systemd/system/homelab-acme.service` | `0644` |
| `homelab-acme.timer` | `/etc/systemd/system/homelab-acme.timer` | `0644` |

Como `root`, crea `/etc/homelab` con permisos `0700`, y estos dos archivos con permisos `0600`:

`/etc/homelab/acme.env` (sustituye los valores de ejemplo):

```ini
ACME_DOMAIN=argocd.lab.example.com
ACME_EMAIL=admin@example.com
```

`/etc/homelab/cloudflare.ini`:

```ini
dns_cloudflare_api_token = TOKEN
```

Crea un token de Cloudflare con `Zone / DNS / Edit`, limitado a la zona del dominio. No uses la API key global ni guardes el token en Git o en el historial de la terminal.

## Emitir, renovar y publicar en la LAN

```bash
systemctl daemon-reload
systemctl start homelab-acme.service
journalctl -u homelab-acme.service -n 30 --no-pager
systemctl enable --now homelab-acme.timer
```

El timer comprueba a diario si toca renovar. El script actualiza el Secret `argocd-server-tls`; Argo CD detecta sus cambios sin reiniciar. No modifica el certificado de otros servicios de Traefik.

Copia `argocd-ingress.yaml.example`, sustituye `argocd.lab.example.com` por el mismo nombre de `ACME_DOMAIN` y aplica el manifiesto con `k3s kubectl apply -f …`. Traefik reenvía el TLS a Argo CD sin terminarlo. Comprueba que el puerto `443` del nodo es accesible solo desde las redes previstas y que el router no lo reenvía desde Internet.

Para comprobar el certificado antes de configurar el DNS local, reemplaza el nombre en ambas partes del comando:

```bash
curl --resolve argocd.lab.example.com:443:10.0.0.10 https://argocd.lab.example.com/healthz
```
