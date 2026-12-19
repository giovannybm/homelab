#!/usr/bin/env bash
set -euo pipefail

host=${HOMELAB_HOST:-root@10.0.0.10}
key=${HOMELAB_SSH_KEY:-$HOME/.ssh/id_ed25519}

ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -i "$key" "$host" bash -s <<'REMOTE'
set -euo pipefail
version=v3.6.7

k3s kubectl create namespace argocd --dry-run=client -o yaml | k3s kubectl apply -f -
k3s kubectl apply --server-side -n argocd \
  -f "https://raw.githubusercontent.com/argoproj/argo-cd/${version}/manifests/install.yaml"

k3s kubectl -n argocd rollout status deployment --timeout=300s
k3s kubectl -n argocd rollout status statefulset --timeout=300s
k3s kubectl -n argocd get pods,svc
REMOTE
