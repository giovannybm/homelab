# GitOps: ZITADEL como aplicación de Argo CD

`apps/zitadel.yaml` define el destino `zitadel` y el origen `services/zitadel` en `main`. Argo CD aplica los cambios automáticamente y corrige diferencias con el clúster. El borrado automático está desactivado y el PVC de bootstrap tiene protección adicional. El namespace, la clave age y el Secret TLS los prepara el bootstrap, no la aplicación.

## Activación inicial

1. La aplicación apunta al repo público `https://github.com/giovannybm/homelab.git`. Argo CD lo lee por HTTPS sin credenciales. Si usas otro remoto, actualiza las referencias en `apps/zitadel.yaml` y `bootstrap/homelab-app.yaml`.
2. En el nodo, aplica `services/zitadel/namespace.yaml` si el namespace aún no existe. Conserva la base de datos, los PVC y el certificado actuales. No reinstales ZITADEL para incorporarlo a Argo CD.
3. Desde tu equipo, instala la clave age fuera de Git como Secret de Kubernetes. Solo el contenedor de SOPS la monta:

   ```bash
   ssh -i ~/.ssh/id_ed25519 root@10.0.0.10 \
     'k3s kubectl -n argocd create secret generic homelab-sops-age --from-file=age.key=/dev/stdin' \
     < "$HOME/.config/sops/age/homelab-pq.txt"
   ```

4. Desde la raíz del repo local, instala el plugin y espera al rollout del repo-server:

   ```bash
   ssh -i ~/.ssh/id_ed25519 root@10.0.0.10 \
     'k3s kubectl apply --server-side -f -' < bootstrap/gitops/sops-cmp.yaml
   ssh -i ~/.ssh/id_ed25519 root@10.0.0.10 \
     'k3s kubectl -n argocd patch deploy argocd-repo-server --type strategic --patch-file=/dev/stdin && k3s kubectl -n argocd rollout status deploy/argocd-repo-server' \
     < bootstrap/gitops/repo-server-patch.yaml
   ```

5. Aplica `bootstrap/homelab-app.yaml` una vez. La aplicación raíz sincroniza el directorio `apps/` y crea `zitadel`. Comprueba que figure como `Synced` y `Healthy` y que `postgres-0` siga usando su PVC existente.

Después, haz commit y push para desplegar cambios. El plugin ejecuta `kustomize build` y agrega el Secret descifrado con SOPS; no ejecuta scripts del repositorio. No incluyas el Secret cifrado en los `resources` de Kustomize. Verifica cada primer despliegue y conserva copias de la base de datos y de la clave age.

## Seguridad y límites

- Cualquiera puede clonar el repo, pero solo los cambios incorporados a `main` se despliegan. Revisa cambios externos antes de fusionarlos. Restringe quién puede escribir en `main` y quién puede leer Secrets o manifiestos generados en Argo CD. Los Secrets en Git están cifrados; los descifrados llegan al clúster y el renderizado puede pasar por la caché de Argo CD.
- La reinicialización de PostgreSQL, la rotación de sus credenciales y las migraciones de datos siguen siendo operaciones explícitas. GitOps no sustituye las copias de seguridad.
- El TLS de la LAN sigue a cargo del timer de lego. No se sube ningún certificado privado a Git.
