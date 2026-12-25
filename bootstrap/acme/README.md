# Public certificate for Argo CD on the LAN

Let's Encrypt validates the subdomain using a TXT record in Cloudflare (DNS-01). You don't need a public A or AAAA record or any open WAN ports. Configure local DNS to resolve the subdomain to `10.0.0.10` on the LAN, or use `/etc/hosts` if you only need access from one machine. Don't enable Cloudflare's public proxy for this route.

## Install on the Debian node

Run `install-lego-arm64.sh` as `root` on the node. It downloads the official lego 5.10.3 binary and verifies its SHA-256 checksum. This binary includes the [Cloudflare DNS provider](https://go-acme.github.io/lego/dns/cloudflare/index.html), which was missing from the Debian package tested here. Copy these files to the node:

| Repository file | Destination | Permissions |
| --- | --- | --- |
| `renew-argocd-cert.sh` | `/usr/local/sbin/renew-argocd-cert` | `0755` |
| `homelab-acme.service` | `/etc/systemd/system/homelab-acme.service` | `0644` |
| `homelab-acme.timer` | `/etc/systemd/system/homelab-acme.timer` | `0644` |

As `root`, create `/etc/homelab` with permissions `0700` and the following two files with permissions `0600`:

`/etc/homelab/acme.env` (replace the example email address with your ACME account email):

```ini
ACME_DOMAIN=*.lab.giobadillo.dev
ACME_EMAIL=admin@example.com
ACME_STATE_DIR=/var/lib/homelab-acme/lego-wildcard
ACME_TLS_TARGETS="zitadel/zitadel-ingress-tls monitoring/grafana-ingress-tls"
```

If you already issued the certificate, use the same email address and `--path` directory you used with lego. The script checks the TXT record through public resolvers independently of your local DNS.

`/etc/homelab/cloudflare.token`: put **only the token** on one line, without quotes or a prefix. If you previously created `cloudflare.ini` for Certbot, don't use it with lego.

Create a Cloudflare token with `Zone / Zone / Read` and `Zone / DNS / Edit`, both scoped to the domain's zone. Systemd passes the token file to lego through `CF_DNS_API_TOKEN_FILE`. Don't use the global API key or put the token in Git or your shell history.

## Issue, renew, and serve the certificate on the LAN

```bash
systemctl daemon-reload
systemctl start homelab-acme.service
journalctl -u homelab-acme.service -n 30 --no-pager
systemctl enable --now homelab-acme.timer
```

The timer runs `lego run` daily. In lego 5, this command issues the first certificate and renews it when due, with dynamic renewal timing enabled by default. The script updates the `argocd-server-tls` Secret, and Argo CD picks up changes without restarting. The script also publishes the wildcard certificate to the Secrets listed in `ACME_TLS_TARGETS` (in `namespace/name` format), provided those namespaces already exist.

Apply `argocd-ingress.yaml` with `k3s kubectl apply -f …`. Traefik presents the wildcard certificate to the browser and re-encrypts traffic to Argo CD, verifying Argo CD's certificate with `ServersTransport`. This lets browsers reuse an HTTP/2 connection across wildcard subdomains without getting a 404 for Argo CD. If you're migrating from the previous configuration, delete `IngressRouteTCP/argocd` in the `argocd` namespace after applying the manifest. Verify that port `443` on the node is reachable only from the intended networks and that the router doesn't forward it from the internet.

To check the certificate before configuring local DNS:

```bash
curl --resolve argocd.lab.giobadillo.dev:443:10.0.0.10 https://argocd.lab.giobadillo.dev/healthz
```
