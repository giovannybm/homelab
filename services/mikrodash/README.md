# MikroDash

[MikroDash en la LAN](https://mikrodash.lab.giobadillo.dev/) corre en una réplica ARM64 administrada por `apps/mikrodash.yaml`. Traefik usa el wildcard de la LAN; no se publica el puerto directo de la aplicación ni el de aprovisionamiento remoto.

- Entra con **ZITADEL**. La configuración OIDC nativa autoriza como administrador solo el `sub` `405283777548386340`. El callback es `/api/auth/sso/callback`.
- Como acceso de emergencia queda `admin`. Su contraseña y el respaldo cifrado del cliente OIDC están en el equipo de administración (`~/.config/homelab/mikrodash-admin-password` y `~/.config/homelab/mikrodash-oidc.sops.yaml`, `0600`).
- Respalda juntos `monitoring/data-mikrodash-0` y la clave SOPS de `credentials.sops.yaml`. No se guardan contraseñas del router en Git.
- La política de red solo permite la API TLS del router `10.0.0.1:8729`, DNS del clúster y HTTPS hacia el ingreso local para ZITADEL. En **Devices**, agrega el nombre del router que coincida con un certificado de confianza y usa una cuenta RouterOS dedicada con `read,api`. No desactives la validación TLS ni uses una cuenta con permisos de escritura.
