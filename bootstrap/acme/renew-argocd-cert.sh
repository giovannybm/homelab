#!/usr/bin/env bash
set -euo pipefail

: "${ACME_DOMAIN:?Configura el subdominio en /etc/homelab/acme.env}"
: "${ACME_EMAIL:?Configura el correo ACME en /etc/homelab/acme.env}"

state=/var/lib/homelab-acme
credentials=/etc/homelab/cloudflare.ini
live="$state/config/live/argocd"

/usr/bin/certbot certonly --non-interactive --agree-tos \
  --email "$ACME_EMAIL" --keep-until-expiring --cert-name argocd \
  --config-dir "$state/config" --work-dir "$state/work" --logs-dir "$state/logs" \
  --dns-cloudflare --dns-cloudflare-credentials "$credentials" \
  --dns-cloudflare-propagation-seconds 60 --domains "$ACME_DOMAIN"

# Reintenta la publicación en Kubernetes incluso si Certbot no necesitó renovar.
/usr/local/bin/k3s kubectl -n argocd create secret tls argocd-server-tls \
  --cert="$live/fullchain.pem" --key="$live/privkey.pem" --dry-run=client -o yaml |
  /usr/local/bin/k3s kubectl -n argocd apply --server-side --field-manager=homelab-acme -f -
