# Beszel

[Panel de Beszel](https://beszel.lab.giobadillo.dev/) · un pod para el hub, con el PVC `beszel-data`; recolector de métricas de la Orange Pi como servicio `beszel-agent.service` en el nodo.

- Administrador inicial: `admin@beszel.lab.giobadillo.dev`. La contraseña inicial está en `~/.config/homelab/beszel-admin-password` en el equipo de administración, y se inyecta al primer arranque con el Secret de SOPS. No se publicó en claro; una vez creada la cuenta, los cambios de contraseña se hacen en el panel.
- Argo CD sincroniza el hub desde `apps/beszel.yaml`. Para reinstalarlo, prepara primero `namespace.yaml`, configura el DNS local y agrega `beszel/beszel-ingress-tls` a `ACME_TLS_TARGETS`.
- El agente ARM64 se instala desde `bootstrap/beszel/install-agent-arm64.sh` con verificación SHA-256. Copia `bootstrap/beszel/beszel-agent.service` a `/etc/systemd/system/`. En el panel, agrega el sistema y guarda su token y la clave pública del hub en `/etc/homelab/beszel-agent.env` (`0600`, no en Git):

  ```ini
  HUB_URL=https://beszel.lab.giobadillo.dev
  KEY="CLAVE_PUBLICA_DEL_HUB"
  TOKEN="TOKEN_DE_ESTE_SISTEMA"
  ```

  Luego ejecuta `systemctl daemon-reload` y `systemctl enable --now beszel-agent.service`. El agente inicia una conexión WebSocket saliente: no abre un puerto SSH ni monta el socket de Docker. Reporta métricas del host, no métricas por pod de K3s.

Respalda el volumen del hub para conservar usuarios, sistemas y las claves de identidad de Beszel.
