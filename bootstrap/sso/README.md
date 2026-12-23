# SSO del homelab

Emisor OIDC: `https://zitadel.lab.giobadillo.dev`. La cuenta principal es `giovanny@lab.giobadillo.dev`. Su contraseña está en `~/.config/homelab/zitadel-giovanny-password` (`0600`) en el equipo de administración; no está en Git. Conserva los administradores locales para incidentes de SSO. Configura MFA en la cuenta principal antes de habilitar acceso remoto.

El proyecto **Homelab SSO** en ZITADEL exige una asignación de proyecto y solo la cuenta principal tiene el rol `homelab-admin`. Grafana y Argo CD conceden administración por el `sub` exacto de esa cuenta. No uses este proyecto para dar acceso a usuarios no administradores sin revisar la política de cada servicio.

| Servicio | Cliente OIDC (Web, Authorization Code + PKCE) |
|---|---|
| Grafana | `https://grafana.lab.giobadillo.dev/login/generic_oauth` |
| Argo CD | `https://argocd.lab.giobadillo.dev/auth/callback` |

**Grafana:** gestionado por Argo CD bajo `services/monitoring`. El secreto del cliente forma parte de `credentials.sops.yaml` de esa aplicación.

**Argo CD:** la configuración de acceso al propio controlador es bootstrap, fuera de sus aplicaciones hijas. Desde la raíz del repo, con SOPS y acceso al nodo:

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

En este clúster fue necesario recrear el pod de Argo CD al habilitar OIDC para que la validación de la sesión usara la configuración TLS del emisor. No desactives la verificación TLS. Si ya hay políticas RBAC personalizadas, intégralas en el parche antes de aplicar: modifica `policy.csv` y `policy.default`.

Respalda los PVC de ZITADEL. Si se reconstruye ZITADEL sin su DB, hay que recrear los clientes y actualizar los secretos y el `sub` en las configuraciones. **Technitium** no se ha conectado: falta identificar la instancia de DNS que se desea integrar. PostgreSQL no es una aplicación web y conserva sus credenciales de servicio.
