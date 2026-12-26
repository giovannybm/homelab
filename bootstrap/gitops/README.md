# GitOps: ZITADEL as an Argo CD application

`apps/zitadel.yaml` sets `zitadel` as the destination namespace and `services/zitadel` on `main` as the source. Argo CD applies changes automatically and corrects drift in the cluster. Automatic pruning is disabled, and the bootstrap PVC has additional protection. Bootstrap sets up the namespace, age key, and TLS Secret separately from the application.

## Initial setup

1. The application points to the public repository `https://github.com/giovannybm/homelab.git`. Argo CD reads it over HTTPS without credentials. If you use a different remote, update the references in `apps/zitadel.yaml` and `bootstrap/homelab-app.yaml`.
2. On the node, apply `services/zitadel/namespace.yaml` if the namespace doesn't exist yet. Keep the existing database, PVCs, and certificate. Don't reinstall ZITADEL to bring it under Argo CD management.
3. From your workstation, install the age key as a Kubernetes Secret without adding it to Git. Only the SOPS container mounts it:

   ```bash
   ssh -i ~/.ssh/id_ed25519 root@10.0.0.10 \
     'k3s kubectl -n argocd create secret generic homelab-sops-age --from-file=age.key=/dev/stdin' \
     < "$HOME/.config/sops/age/homelab-pq.txt"
   ```

4. From the root of your local repository, install the plugin and wait for the repo-server rollout:

   ```bash
   ssh -i ~/.ssh/id_ed25519 root@10.0.0.10 \
     'k3s kubectl apply --server-side -f -' < bootstrap/gitops/sops-cmp.yaml
   ssh -i ~/.ssh/id_ed25519 root@10.0.0.10 \
     'k3s kubectl -n argocd patch deploy argocd-repo-server --type strategic --patch-file=/dev/stdin && k3s kubectl -n argocd rollout status deploy/argocd-repo-server' \
     < bootstrap/gitops/repo-server-patch.yaml
   ```

5. Apply `bootstrap/homelab-app.yaml` once. The root application syncs the `apps/` directory and creates the `zitadel` application. Verify that it is `Synced` and `Healthy` and that `postgres-0` still uses its existing PVC.

Then commit and push to deploy changes. The plugin runs `kustomize build` and appends the Secret decrypted by SOPS; it doesn't run repository scripts. Don't include the encrypted Secret in Kustomize `resources`. Verify each initial deployment and keep backups of the database and the age key.

## Argo CD placement on Zima

Argo CD is bootstrapped outside the root GitOps application. Once `zima` is `Ready`, apply `bootstrap/gitops/argocd-zima-placement.patch.yaml` as a strategic patch to the six Argo CD Deployments and the `argocd-application-controller` StatefulSet. Patch one workload at a time, wait for its rollout, and verify that its pods are Ready on Zima before moving on. Reapply the placement after reinstalls if the upstream manifests remove it. If Zima is unavailable during recovery, omit the patch until the node returns.

Traefik and the K3s control plane can remain on the Orange Pi during this stage; moving the Argo CD pods does not change the ingress IP or migrate the Kubernetes API.

## Security and limitations

- Anyone can clone the repository, but only changes merged into `main` are deployed. Review external changes before merging them. Restrict who can write to `main` and who can read Secrets or generated manifests in Argo CD. Secrets in Git are encrypted; decrypted Secrets reach the cluster, and rendered manifests may pass through Argo CD's cache.
- Reinitializing PostgreSQL, rotating its credentials, and migrating data still require explicit action. GitOps doesn't replace backups.
- The lego timer still manages LAN TLS. No private certificates are committed to Git.
