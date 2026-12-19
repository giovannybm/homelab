#!/usr/bin/env bash
set -euo pipefail

: "${ACME_DOMAIN:?Configura el subdominio en /etc/homelab/acme.env}"
: "${ACME_EMAIL:?Configura el correo ACME en /etc/homelab/acme.env}"

state=${ACME_STATE_DIR:-/var/lib/homelab-acme/lego}
export CLOUDFLARE_PROPAGATION_TIMEOUT=${CLOUDFLARE_PROPAGATION_TIMEOUT:-300}
export CF_DNS_API_TOKEN_FILE="${CREDENTIALS_DIRECTORY:?Ejecuta homelab-acme.service}/cloudflare.token"

domain=${ACME_DOMAIN,,}
if [[ ! $domain =~ ^(\*\.)?([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z0-9]([a-z0-9-]*[a-z0-9])?$ ]]; then
  echo 'ACME_DOMAIN debe ser un nombre DNS sin punto final, con *. inicial opcional.' >&2
  exit 1
fi
# lego guarda *.example.com como _.example.com.
cert_id=${domain/\*/_}
cert="$state/certificates/$cert_id.crt"
key="$state/certificates/$cert_id.key"
/usr/local/bin/lego run --path "$state" --server https://acme-v02.api.letsencrypt.org/directory \
  --email "$ACME_EMAIL" --accept-tos --dns cloudflare \
  --dns.resolvers 1.1.1.1:53 --dns.resolvers 8.8.8.8:53 --domains "$domain"

# Publica la cadena de lego incluso si todavía no tocaba renovar.
/usr/local/bin/k3s kubectl -n argocd create secret tls argocd-server-tls \
  --cert="$cert" --key="$key" --dry-run=client -o yaml |
  /usr/local/bin/k3s kubectl -n argocd label --local -f - app.kubernetes.io/part-of=argocd -o yaml |
  /usr/local/bin/k3s kubectl -n argocd apply --server-side --field-manager=homelab-acme -f -

if [[ ${ACME_ZITADEL_TLS:-false} == true ]]; then
  /usr/local/bin/k3s kubectl -n zitadel create secret tls zitadel-ingress-tls \
    --cert="$cert" --key="$key" --dry-run=client -o yaml |
    /usr/local/bin/k3s kubectl -n zitadel apply --server-side --field-manager=homelab-acme -f -
fi
