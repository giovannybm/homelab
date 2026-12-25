# Homelab GitOps

Single-node cluster: Orange Pi 3B (`orangepi3b`, ARM64) at `10.0.0.10`, running K3s, Traefik, and `local-path` storage. Use images compatible with `linux/arm64`.

- `bootstrap/install-argocd.sh`: installs the pinned version of Argo CD on the existing K3s cluster without reinstalling K3s.
- `bootstrap/homelab-app.yaml`: root application that syncs services from Git.
- `bootstrap/gitops/`: installation instructions for the Argo CD SOPS plugin.
- `bootstrap/acme/`: Let's Encrypt certificates using lego and Cloudflare DNS-01.
- `apps/`: Argo CD applications, one per service.
- `services/`: manifests, Kustomize configurations, or Helm charts for each service.

## Access Argo CD

Until you enable LAN access with [Let's Encrypt and Cloudflare DNS-01](bootstrap/acme/README.md), open a tunnel from your workstation and keep it running:

```bash
ssh -i ~/.ssh/id_ed25519 -L 127.0.0.1:8443:127.0.0.1:8443 root@10.0.0.10 \
  'k3s kubectl -n argocd port-forward svc/argocd-server 8443:443'
```

Open <https://localhost:8443> (Argo CD uses a self-signed certificate by default). The initial username is `admin`. If you haven't changed the password yet, retrieve it locally:

```bash
ssh -i ~/.ssh/id_ed25519 root@10.0.0.10 \
  'k3s kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d; echo'
```

Change the password after your first sign-in. Once you've confirmed you can sign in with the new password, delete the initial Secret:

```bash
ssh -i ~/.ssh/id_ed25519 root@10.0.0.10 \
  'k3s kubectl -n argocd delete secret argocd-initial-admin-secret'
```

## Connect the repository

Follow the [GitOps setup guide](bootstrap/gitops/README.md) to bring ZITADEL under Argo CD management and decrypt its secrets with SOPS. Once the root application is active, changes pushed to `main` sync automatically. Restrict who can write to that branch, put new service configurations under `services/`, and put their applications under `apps/`.
