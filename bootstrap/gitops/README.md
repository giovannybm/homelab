# GitOps: ZITADEL como aplicación de Argo CD

`apps/zitadel.yaml` define el destino `zitadel` y el origen `services/zitadel` en `main`. Argo CD aplica los cambios automáticamente y corrige diferencias con el clúster. El borrado automático está desactivado y el PVC de bootstrap tiene protección adicional. El namespace, la clave age y el Secret TLS los prepara el bootstrap, no la aplicación.

## Activación inicial

1. Publica este repo en el remoto **privado** aprobado. La aplicación apunta a `https://github.com/giovannybm/homelab.git`; si usas otro remoto, actualiza **ambas** referencias en `apps/zitadel.yaml`. Registra el repo en Argo CD con una credencial de solo lectura, limitada a ese repo. No uses ni la llave SSH del nodo ni un token de Cloudflare.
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

5. Configura `repoURL` en una copia de `bootstrap/homelab-app.yaml.example` y aplícala una vez. La aplicación raíz sincroniza el directorio `apps/` y crea `zitadel`. Comprueba que figure como `Synced` y `Healthy` y que `postgres-0` siga usando su PVC existente.

Después, haz commit y push para desplegar cambios. El plugin ejecuta `kustomize build` y agrega el Secret descifrado con SOPS; no ejecuta scripts del repositorio. No incluyas el Secret cifrado en los `resources` de Kustomize. Verifica cada primer despliegue y conserva copias de la base de datos y de la clave age.

## Seguridad y límites

- Restringe quién puede escribir en `main` y quién puede leer Secrets o manifiestos generados en Argo CD. El cifrado es para Git: los Secrets descifrados llegan al clúster y el renderizado puede pasar por la caché de Argo CD. Si compartes el repositorio con gente no confiable, no les des permiso de escritura.
- La reinicialización de PostgreSQL, la rotación de sus credenciales y las migraciones de datos siguen siendo operaciones explícitas. GitOps no sustituye las copias de seguridad.
- El TLS de la LAN sigue a cargo del timer de lego. No se sube ningún certificado privado a Git.
