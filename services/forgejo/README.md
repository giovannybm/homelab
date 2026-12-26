# Forgejo on K3s

The `forgejo` Argo CD application uses the `homelab-sops-v1` plugin. Forgejo and PostgreSQL run in the `forgejo` namespace on the `zima` node, with retained local volumes on the RAID. Traefik serves `https://forgejo.lab.giobadillo.dev/` through the LAN ingress, not a public Cloudflare Tunnel. PostgreSQL has no external route. Local self-registration and Git over SSH are disabled. Argo CD still uses GitHub as its source.

## Operations

Use `https://forgejo.lab.giobadillo.dev/` from the LAN. The former Compose units are disabled on Zima; their original storage directories remain a rollback copy. Traefik can remain on the Orange Pi while the Forgejo and PostgreSQL pods run on Zima. The ACME service renews `forgejo/forgejo-ingress-tls` along with the other LAN TLS Secrets.

## ZITADEL sign-in

On the Forgejo sign-in page, select **ZITADEL** and sign in as `giovanny@lab.giobadillo.dev`. The provider requires the primary account's exact `sub` claim and is registered in ZITADEL's **Homelab SSO** project. The first successful sign-in creates a separate, non-admin Forgejo account. The existing `homelab-admin` account remains available for local administrator access and SSO outages.

Forgejo stores the OAuth source in PostgreSQL, not in the Kubernetes deployment. Restore that database to recover the provider and account mappings. The client ID and secret are backed up separately in `bootstrap/sso/forgejo-oidc.sops.yaml`; this file is not applied to the cluster. If the database cannot be recovered, recreate the provider as `ZITADEL`, using the issuer's discovery endpoint, scopes `openid`, `profile`, and `email`, and the exact primary-account `sub` claim. Do not remove the local administrator account before testing a replacement.

## Cutover from Docker Compose

This is the procedure used for the initial cutover. For a future recovery or another storage move, pause automated sync until the data and ingress have been verified.

1. Verify that the RAID is healthy and mounts at `/srv/storage` after a reboot. Join Zima to K3s as a `Ready` node named `zima` and ensure its K3s service cannot start without the RAID. Check that the Forgejo hostname resolves to the active Traefik ingress IP on the LAN.
2. Take and verify a logical backup of PostgreSQL and a backup of the Forgejo data. Stop the standalone Forgejo HTTP socket and application, then stop PostgreSQL cleanly. Disable the standalone units to prevent the old instance starting unexpectedly. Keep the original data as a rollback copy.
3. Copy the stopped data directories to separate paths, preserving numeric ownership and permissions: `/srv/storage/forgejo/data` to `/srv/storage/k3s/storage/forgejo-data` and `/srv/storage/forgejo/postgres` to `/srv/storage/k3s/storage/forgejo-postgres`. These must be on the RAID, not on the eMMC. The manifests pin the same images as the standalone deployment and refuse to start without the copied configuration and PostgreSQL 17 data. If the original database password has changed, update the SOPS Secret before syncing.
4. Ensure the `forgejo` namespace exists. Bootstrap `forgejo/forgejo-ingress-tls` with the current LAN wildcard certificate and include that Secret in `ACME_TLS_TARGETS` so certificate renewal keeps it current. Never commit the TLS private key.
5. Manually sync the Forgejo application. Verify that both PVCs are bound, both deployments are ready on Zima, and HTTPS validates through Traefik. Confirm existing login and repository access. Only then enable automated sync. If you need to roll back, stop the Kubernetes workloads before restarting the old instance; writes after cutover live in the new copy and must be reconciled first.
