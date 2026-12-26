# Homelab GitOps

Two-node K3s cluster: Zima (`zima`, AMD64, `10.0.0.11`) runs the control plane; the Orange Pi 3B (`orangepi3b`, ARM64, `10.0.0.10`) is a worker and still hosts Traefik and the remaining `local-path` workloads. The Kubernetes API is `https://10.0.0.11:6443`. LAN application URLs still resolve to the Orange Pi. Use images compatible with the node they run on, or publish multi-architecture images.

- `bootstrap/install-argocd.sh`: installs the pinned version of Argo CD on the existing K3s cluster without reinstalling K3s.
- `bootstrap/homelab-app.yaml`: root application that syncs services from Git.
- `bootstrap/gitops/`: installation instructions for the Argo CD SOPS plugin.
- `bootstrap/acme/`: Let's Encrypt certificates using lego and Cloudflare DNS-01.
- `apps/`: Argo CD applications, one per service.
- `services/`: manifests, Kustomize configurations, or Helm charts for each service.

## K3s control plane

Zima starts the `k3s` systemd service using `/etc/rancher/k3s/zima-server.yaml`. The SQLite database is at `/srv/storage/k3s-agent/server/db/state.db` on RAID. The old `k3s-agent` service is disabled on Zima; its data directory was reused to preserve the node runtime. The service checks the RAID mount by filesystem UUID before starting. The Orange Pi runs `k3s-agent`; its `k3s kubectl` configuration points to Zima so node-local tasks such as certificate renewal can still access the cluster.

- On Zima: `ssh zima 'sudo -n /usr/local/bin/k3s kubectl get nodes'`.
- On the Orange Pi: `ssh orangepi 'k3s kubectl get nodes'`.
- The verified cutover backups are root-only: `/srv/storage/migration-staging/k3s-control-plane-SV6KimsY/` on Zima and `/var/backups/k3s-control-plane-cutover/` on the Orange Pi. They contain sensitive cluster state, not application volume backups. Keep an independent backup. Do not restart the old Orange Pi server against its stale SQLite copy after Zima has accepted changes. Stop the active server and reconcile or restore current state before a future failback.
- Verify that the RAID assembles and mounts automatically at the first scheduled Zima reboot. Do not bypass the startup guard if the mount is missing.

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
