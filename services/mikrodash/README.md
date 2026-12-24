# MikroDash

[MikroDash en la LAN](https://mikrodash.lab.giobadillo.dev/) corre en una réplica ARM64 administrada por `apps/mikrodash.yaml`. Traefik usa el wildcard de la LAN; no se publica el puerto directo de la aplicación ni el de aprovisionamiento remoto.

- La cuenta local `admin` se inicializa una sola vez. La contraseña se conserva en el equipo de administración (`~/.config/homelab/mikrodash-admin-password`, `0600`).
- Respalda juntos `monitoring/data-mikrodash-0` y la clave SOPS de `credentials.sops.yaml`. No se guardan contraseñas del router en Git.
- La política de red solo permite la API TLS del router `10.0.0.1:8729`, DNS del clúster y HTTPS hacia el ingreso local para ZITADEL. En **Devices**, agrega el nombre del router que coincida con un certificado de confianza y usa una cuenta RouterOS dedicada con `read,api`. No desactives la validación TLS ni uses una cuenta con permisos de escritura.
