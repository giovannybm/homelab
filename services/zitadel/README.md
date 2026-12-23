# ZITADEL

Dos pods en K3s: un pod de ZITADEL (`api` y `login` v2 en el mismo pod) y uno de PostgreSQL 17. El disco de PostgreSQL y el token interno de Login V2 viven en PVC `local-path`. No hay alta disponibilidad, y una actualización de ZITADEL reinicia su único pod.

- Consola: <https://zitadel.lab.giobadillo.dev/ui/console/>.
- Cuenta principal: `giovanny@lab.giobadillo.dev`. La contraseña aleatoria está en `~/.config/homelab/zitadel-giovanny-password` en el equipo de administración (`0600`).
- Acceso de emergencia: `admin@zitadel.lab.giobadillo.dev`. La contraseña ya se rotó y está en `~/.config/homelab/zitadel-recovery-password` (`0600`).
- Integraciones OIDC: [SSO del homelab](../../bootstrap/sso/README.md).
- DNS: agrega `zitadel.lab.giobadillo.dev → 10.0.0.10` en el DNS de la LAN o en `/etc/hosts`. Traefik usa el wildcard de Let’s Encrypt que renueva `homelab-acme.timer`. La base de datos no se publica en Traefik.

## SOPS y despliegue

`.sops.yaml` define el destinatario híbrido age (ML-KEM-768 + X25519). `credentials.sops.yaml` contiene solo credenciales cifradas; la clave privada está fuera de Git en `~/.config/sops/age/homelab-pq.txt`. Guarda una copia segura de esa clave fuera del equipo. El despliegue inicial se hizo con descifrado local. La [activación de GitOps](../../bootstrap/gitops/README.md) prepara Argo CD para adoptar el despliegue y descifrar SOPS desde el repositorio. La clave privada no se publica.

Solo para una instalación nueva sin restaurar la DB, la contraseña de bootstrap se puede leer así. No es la contraseña de emergencia vigente:

```bash
SOPS_AGE_KEY_FILE="$HOME/.config/sops/age/homelab-pq.txt" \
  sops decrypt --extract '["data"]["admin-password"]' services/zitadel/credentials.sops.yaml | base64 -d
printf '\n'
```

Para instalar o restaurar los manifiestos, crea primero `namespace.yaml` en K3s y descifra el Secret al vuelo:

```bash
SOPS_AGE_KEY_FILE="$HOME/.config/sops/age/homelab-pq.txt" \
  sops decrypt services/zitadel/credentials.sops.yaml | \
  ssh -i ~/.ssh/id_ed25519 root@10.0.0.10 \
    'k3s kubectl apply --server-side --field-manager=homelab-sops -f -'
```

Aplica luego `k3s kubectl apply --server-side -k services/zitadel` desde una copia de los manifiestos en el nodo (o con un `kubectl` autorizado desde tu equipo). Para publicar el certificado, incluye `zitadel/zitadel-ingress-tls` en `ACME_TLS_TARGETS` de `/etc/homelab/acme.env` y ejecuta `systemctl start homelab-acme.service`.

Haz copias de la base de datos y del volumen de bootstrap. Conserva el `masterkey`: ZITADEL lo necesita para descifrar sus datos. Cambiar la contraseña de la DB en SOPS no cambia la contraseña ya inicializada en PostgreSQL; debe rotarse de forma coordinada.
