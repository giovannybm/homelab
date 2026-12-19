# Homelab GitOps

Clúster de un nodo: Orange Pi 3B (`orangepi3b`, ARM64), `10.0.0.10`, con K3s, Traefik y almacenamiento `local-path`. Usa imágenes compatibles con `linux/arm64`.

- `bootstrap/install-argocd.sh`: instala la versión fijada de Argo CD en el K3s existente, sin reinstalar K3s.
- `bootstrap/homelab-app.yaml.example`: plantilla para conectar el repositorio a Argo CD.
- `apps/`: aplicaciones de Argo CD, una por servicio.
- `services/`: manifiestos, configuraciones de Kustomize o charts de cada servicio.

## Acceso a Argo CD

Mientras no actives el acceso por LAN con [Let's Encrypt y Cloudflare DNS‑01](bootstrap/acme/README.md), abre el túnel desde tu equipo y mantenlo activo:

```bash
ssh -i ~/.ssh/id_ed25519 -L 127.0.0.1:8443:127.0.0.1:8443 root@10.0.0.10 \
  'k3s kubectl -n argocd port-forward svc/argocd-server 8443:443'
```

Abre <https://localhost:8443> (Argo CD usa un certificado autofirmado por defecto). El usuario inicial es `admin`. Si aún no cambiaste la contraseña, recupérala localmente:

```bash
ssh -i ~/.ssh/id_ed25519 root@10.0.0.10 \
  'k3s kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d; echo'
```

Cambia la contraseña tras el primer acceso. Una vez confirmado que puedes entrar con la nueva contraseña, elimina el Secret inicial:

```bash
ssh -i ~/.ssh/id_ed25519 root@10.0.0.10 \
  'k3s kubectl -n argocd delete secret argocd-initial-admin-secret'
```

## Conectar el repositorio

1. Publica `main` en un repositorio Git de confianza, preferentemente privado.
2. Si es privado, registra el remoto en Argo CD con una credencial de solo lectura que no esté en Git (por ejemplo, una deploy key dedicada, no la llave de acceso al servidor).
3. Añade el primer servicio bajo `services/` y su `Application` bajo `apps/`. Restringe quién puede escribir en `main`: esas aplicaciones definen qué se despliega en el clúster.
4. Copia la plantilla a un archivo local, sustituye `repoURL` por la URL registrada en Argo CD y aplícala:

   ```bash
   ssh -i ~/.ssh/id_ed25519 root@10.0.0.10 \
     'k3s kubectl apply -f -' < /ruta/a/homelab-app.yaml
   ```

5. Sincroniza `homelab` manualmente y después la aplicación del servicio.
