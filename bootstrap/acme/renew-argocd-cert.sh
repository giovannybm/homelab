#!/usr/bin/env bash
set -euo pipefail

: "${ACME_DOMAIN:?Configura el subdominio en /etc/homelab/acme.env}"
: "${ACME_EMAIL:?Configura el correo ACME en /etc/homelab/acme.env}"

state=/var/lib/homelab-acme/lego
export CF_DNS_API_TOKEN_FILE="${CREDENTIALS_DIRECTORY:?Ejecuta homelab-acme.service}/cloudflare.token"

domain=${ACME_DOMAIN,,}
if [[ ! $domain =~ ^([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z0-9]([a-z0-9-]*[a-z0-9])?$ ]]; then
  echo 'ACME_DOMAIN debe ser un nombre DNS exacto, sin comodín ni punto final.' >&2
  exit 1
fi
cert="$state/certificates/$domain.crt"
key="$state/certificates/$domain.key"
lego=(/usr/local/bin/lego --path "$state" --server https://acme-v02.api.letsencrypt.org/directory
  --email "$ACME_EMAIL" --accept-tos --dns cloudflare --domains "$domain")

if [[ -s $cert && -s $key ]]; then
  "${lego[@]}" renew --dynamic
else
  "${lego[@]}" run
fi

# Publica la cadena de lego incluso si todavía no tocaba renovar.
/usr/local/bin/k3s kubectl -n argocd create secret tls argocd-server-tls \
  --cert="$cert" --key="$key" --dry-run=client -o yaml |
  /usr/local/bin/k3s kubectl -n argocd apply --server-side --field-manager=homelab-acme -f -
