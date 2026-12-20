# Activepieces

[Activepieces en la LAN](https://activepieces.lab.giobadillo.dev/) · edición Community · una réplica con PostgreSQL + pgvector persistente en el PVC `activepieces-data` y una cola Redis. PostgreSQL y Redis corren en el mismo pod y solo escuchan por loopback. La cola no se conserva tras un reinicio.

- Argo CD sincroniza `apps/activepieces.yaml` y `services/activepieces/` desde `main`. El Secret contiene `AP_ENCRYPTION_KEY`, `AP_JWT_SECRET` y la contraseña de PostgreSQL, cifrados con SOPS + age poscuántico.
- El administrador local es `admin@activepieces.lab.giobadillo.dev`. La contraseña inicial está solo en el equipo de administración, en `~/.config/homelab/activepieces-admin-password` (permisos `0600`). El SSO nativo de Activepieces requiere Enterprise; no se habilitó ZITADEL para esta instalación.
- Traefik usa el wildcard de Let’s Encrypt. Para reconstruirlo en otro clúster, aplica `namespace.yaml` y añade `activepieces/activepieces-ingress-tls` a `ACME_TLS_TARGETS`. Crea el primer administrador por port-forward antes de habilitar la ruta de Traefik. El DNS local apunta `activepieces.lab.giobadillo.dev` a `10.0.0.10`.
- Las solicitudes de webhook deben venir de una red que pueda alcanzar el nodo. No se abrieron puertos de Internet.

El PVC anterior `n8n/n8n-data` se conserva para recuperación. Los flujos de n8n no se convierten automáticamente a Activepieces.

Respalda el volumen y la clave age. Conserva `AP_ENCRYPTION_KEY`: sin ella no se pueden leer las conexiones almacenadas después de restaurar la base de datos.
