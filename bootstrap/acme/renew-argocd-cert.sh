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

extra_targets=${ACME_TLS_TARGETS:-}
if [[ -z $extra_targets && ${ACME_ZITADEL_TLS:-false} == true ]]; then
  extra_targets=zitadel/zitadel-ingress-tls
fi
read -r -a targets <<< "$extra_targets"
for target in "${targets[@]}"; do
  if [[ ! $target =~ ^[a-z0-9][a-z0-9-]*/[a-z0-9][a-z0-9.-]*$ ]]; then
    echo "Destino TLS inválido (se espera namespace/secret): $target" >&2
    exit 1
  fi
  namespace=${target%/*}
  secret=${target#*/}
  /usr/local/bin/k3s kubectl -n "$namespace" create secret tls "$secret" \
    --cert="$cert" --key="$key" --dry-run=client -o yaml |
    /usr/local/bin/k3s kubectl -n "$namespace" apply --server-side --field-manager=homelab-acme -f -
  if [[ $target == monitoring/postgres-lan-tls ]]; then
    # A Secret volume may take a kubelet sync cycle to update after apply.
    expected=$(sha256sum "$cert" | cut -d' ' -f1)
    projected=''
    for ((attempt=0; attempt<30; attempt++)); do
      output=$(/usr/local/bin/k3s kubectl -n monitoring exec sts/postgres -c postgres -- \
        sha256sum /run/postgres-tls-source/tls.crt 2>/dev/null) || true
      projected=${output%% *}
      if [[ $projected == "$expected" ]]; then break; fi
      sleep 5
    done
    if [[ $projected != "$expected" ]]; then
      echo 'No se pudo verificar la proyección del certificado de PostgreSQL.' >&2
      exit 1
    fi
    /usr/local/bin/k3s kubectl -n monitoring exec sts/postgres -c postgres -- \
      /bin/sh /etc/postgres-lan/sync-tls.sh reload
  fi
done
