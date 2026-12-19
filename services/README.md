# Servicios

Crea un directorio por servicio, por ejemplo `services/mi-servicio/`. Guarda ahí los manifiestos de Kubernetes, un `kustomization.yaml` o un chart Helm. No guardes credenciales, kubeconfigs ni manifiestos `Secret` sin cifrar; los valores en base64 no están cifrados.
