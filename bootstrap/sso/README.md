# Homelab SSO

The OIDC issuer is `https://zitadel.lab.giobadillo.dev`. The primary account is `giovanny@lab.giobadillo.dev`. Its password is stored in `~/.config/homelab/zitadel-giovanny-password` (`0600`) on the administration workstation, not in Git. Keep local administrator accounts for SSO incidents. Set up MFA on the primary account before enabling remote access.

The **Homelab SSO** project in ZITADEL requires a project assignment, and only the primary account has the `homelab-admin` role. Grafana and Argo CD grant administrator access based on that account's exact `sub` claim. Don't use this project to give non-admin users access without reviewing each service's policy.

| Service | OIDC client (Web, Authorization Code + PKCE) |
|---|---|
| Grafana | `https://grafana.lab.giobadillo.dev/login/generic_oauth` |
| Argo CD | `https://argocd.lab.giobadillo.dev/auth/callback` |
| Forgejo | `https://forgejo.lab.giobadillo.dev/user/oauth2/ZITADEL/callback` |

**Grafana:** Argo CD manages it under `services/monitoring`. The client secret is part of that application's `credentials.sops.yaml`.

**Forgejo:** The OAuth source is stored in Forgejo's PostgreSQL database. See [Forgejo operations](../../services/forgejo/README.md#zitadel-sign-in) for the login policy and recovery procedure.

**Argo CD:** Access to the controller itself is configured during bootstrap, outside its child applications. Run these commands from the repository root with SOPS installed and access to the node:

```bash
export SOPS_AGE_KEY_FILE="$HOME/.config/sops/age/homelab-pq.txt"
node='root@10.0.0.10'
sops decrypt bootstrap/sso/argocd-oidc.sops.yaml \
  | ssh "$node" 'k3s kubectl apply --server-side --field-manager=homelab-sso -f -'
ssh "$node" 'k3s kubectl -n argocd patch cm argocd-rbac-cm --type=merge --patch-file=/dev/stdin' \
  < bootstrap/sso/argocd-rbac.patch.yaml
ssh "$node" 'k3s kubectl -n argocd patch cm argocd-cm --type=merge --patch-file=/dev/stdin' \
  < bootstrap/sso/argocd-cm.patch.yaml
ssh "$node" 'k3s kubectl -n argocd rollout restart deployment/argocd-server && k3s kubectl -n argocd rollout status deployment/argocd-server'
```

On this cluster, enabling OIDC required recreating the Argo CD pod so that session validation would use the issuer's TLS configuration. Don't disable TLS verification. If you already have custom RBAC policies, merge them into the patch by updating `policy.csv` and `policy.default` before applying it.

Back up the ZITADEL PVCs. If you rebuild ZITADEL without its database, recreate the clients and update the secrets and `sub` in the service configurations. **Technitium** isn't connected: the DNS instance to integrate hasn't been identified yet. PostgreSQL isn't a web application and keeps its own service credentials.
