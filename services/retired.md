# Servicios retirados

Activepieces y Beszel ya no se despliegan desde `main`. Se conservaron los namespaces y estos recursos para recuperación:

| Namespace | PVC | Secret de la aplicación |
|---|---|---|
| `activepieces` | `activepieces-data` | `activepieces-credentials` |
| `beszel` | `beszel-data` | `beszel-credentials` |

No borres los namespaces ni los PVC si necesitas recuperar los datos. Los manifiestos anteriores (incluidos los secretos cifrados con SOPS) están en el commit `3934c2b`. Si restauras Beszel, reactiva o vuelve a configurar su cliente en ZITADEL, restablece su destino ACME y reinstala el agente ARM64 solo si necesitas métricas del nodo. Para restaurar Activepieces, conserva sus claves originales de cifrado y las credenciales de PostgreSQL.
