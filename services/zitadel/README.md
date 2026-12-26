# ZITADEL

K3s runs two pods on Zima: one for ZITADEL (`api` and Login V2 in the same pod) and one for PostgreSQL 17. The `zitadel-zima-postgres` and `zitadel-zima-bootstrap` PVCs use retained local volumes on the RAID under `/srv/storage/k3s/storage`. There is no high availability, and updating ZITADEL restarts its only pod.

- Console: <https://zitadel.lab.giobadillo.dev/ui/console/>.
- Primary account: `giovanny@lab.giobadillo.dev`. The randomly generated password is stored in `~/.config/homelab/zitadel-giovanny-password` on the administration workstation (`0600`).
- Emergency access: `admin@zitadel.lab.giobadillo.dev`. The password has already been rotated and is stored in `~/.config/homelab/zitadel-recovery-password` (`0600`).
- OIDC integrations: [Homelab SSO](../../bootstrap/sso/README.md).
- DNS: add `zitadel.lab.giobadillo.dev → 10.0.0.10` to LAN DNS or `/etc/hosts`. Traefik uses the Let's Encrypt wildcard certificate renewed by `homelab-acme.timer`. The database isn't exposed through Traefik.

## SOPS and deployment

`.sops.yaml` defines the hybrid age recipient (ML-KEM-768 + X25519). `credentials.sops.yaml` contains only encrypted credentials. The private key is kept outside Git in `~/.config/sops/age/homelab-pq.txt`. Keep a secure copy of that key off the workstation. The initial deployment used local decryption. The [GitOps setup guide](../../bootstrap/gitops/README.md) prepares Argo CD to adopt the deployment and decrypt the repository's SOPS-encrypted secrets. The private key isn't published.

Only for a fresh installation that doesn't restore the database, use the following command to read the bootstrap password. This isn't the current emergency password:

```bash
SOPS_AGE_KEY_FILE="$HOME/.config/sops/age/homelab-pq.txt" \
  sops decrypt --extract '["data"]["admin-password"]' services/zitadel/credentials.sops.yaml | base64 -d
printf '\n'
```

To install or restore the manifests, apply `namespace.yaml` in K3s first, then decrypt the Secret on the fly:

```bash
SOPS_AGE_KEY_FILE="$HOME/.config/sops/age/homelab-pq.txt" \
  sops decrypt services/zitadel/credentials.sops.yaml | \
  ssh -i ~/.ssh/id_ed25519 root@10.0.0.10 \
    'k3s kubectl apply --server-side --field-manager=homelab-sops -f -'
```

Then run `k3s kubectl apply --server-side -k services/zitadel` from a copy of the manifests on the node (or use an authorized `kubectl` from your workstation). To publish the certificate, add `zitadel/zitadel-ingress-tls` to `ACME_TLS_TARGETS` in `/etc/homelab/acme.env` and run `systemctl start homelab-acme.service`.

Back up the database and the bootstrap volume. Keep the `masterkey`: ZITADEL needs it to decrypt its data. Changing the database password in SOPS doesn't change the password already set in PostgreSQL. Rotate them together.

The final Orange Pi cutover export and bootstrap archive are in Zima's root-only `/srv/storage/migration-staging/zitadel-final-x4mDpyY4/`. The original `pgdata-postgres-0` and `zitadel-bootstrap` claims on Orange Pi are retained. They are not current after cutover; reconcile newer writes before failing back. Never run both databases behind the `postgres` Service at the same time.
