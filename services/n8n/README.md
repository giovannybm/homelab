# n8n

[n8n en la LAN](https://n8n.lab.giobadillo.dev/) · una réplica · SQLite persistente en el PVC `n8n-data`. Traefik termina TLS con el wildcard de lego. No necesitas PostgreSQL, Redis ni otro pod para este modo de ejecución.

- Usuario inicial: `admin@n8n.lab.giobadillo.dev`. El dueño se gestiona por variables de entorno y no se cambia desde la interfaz. La contraseña inicial se guardó solo en el equipo de administración (`~/.config/homelab/n8n-owner-password`, permisos `0600`); no se publicó.
- Argo CD sincroniza `apps/n8n.yaml` y `services/n8n/` desde `main`. El Secret `credentials.sops.yaml` contiene el hash de la contraseña y `N8N_ENCRYPTION_KEY`, cifrados con SOPS + age poscuántico.
- Para reinstalar en otro clúster, prepara `namespace.yaml` y añade `n8n/n8n-ingress-tls` a `ACME_TLS_TARGETS` en el nodo ACME. El DNS de la LAN debe apuntar `n8n.lab.giobadillo.dev` a `10.0.0.10`.
- Los webhooks solo son accesibles para quien pueda llegar a la LAN. Un servicio externo no podrá dispararlos directamente mientras el nodo siga sin acceso entrante desde Internet.

Respalda el PVC y la clave de age. Conserva `N8N_ENCRYPTION_KEY`: sin ella no podrás recuperar las credenciales de los workflows a partir de una copia de SQLite. Si rotas el hash del dueño en SOPS, reinicia el Deployment para que n8n lea el nuevo valor al arrancar. Las actualizaciones reinician la única réplica.
