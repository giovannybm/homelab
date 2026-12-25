# MikroDash

[MikroDash on the LAN](https://mikrodash.lab.giobadillo.dev/) runs as a single ARM64 replica managed by `apps/mikrodash.yaml`. Traefik uses the LAN wildcard certificate. Neither the application's direct port nor the remote provisioning port is exposed.

- Sign in with **ZITADEL**. The native OIDC configuration grants administrator access only to `sub` `405283777548386340`. The callback is `/api/auth/sso/callback`.
- The `admin` account is available for emergency access. Its password and the encrypted backup of the OIDC client are on the administration workstation (`~/.config/homelab/mikrodash-admin-password` and `~/.config/homelab/mikrodash-oidc.sops.yaml`, `0600`).
- Back up `monitoring/data-mikrodash-0` and the SOPS key for `credentials.sops.yaml` together. Router passwords aren't stored in Git.
- The network policy allows only the router's TLS API at `10.0.0.1:8729`, cluster DNS, and HTTPS to the local ingress for ZITADEL. In **Devices**, enter a router hostname that matches a trusted certificate and use a dedicated RouterOS account with `read,api` permissions. Don't disable TLS verification or use an account with write permissions.
