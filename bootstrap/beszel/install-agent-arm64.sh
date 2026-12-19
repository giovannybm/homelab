#!/usr/bin/env bash
set -euo pipefail

[[ $(uname -m) == aarch64 && $(uname -s) == Linux ]] || {
  echo 'Este instalador está preparado para Linux ARM64.' >&2
  exit 1
}

version=0.21.2
archive=beszel-agent_linux_arm64.tar.gz
sha256=4f5dcea27c3f9e2ba30218e7d7039f4df548ded1c470df9eefe00975722aad13
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
curl --fail --silent --show-error --location --retry 2 \
  -o "$archive" "https://github.com/henrygd/beszel/releases/download/v${version}/${archive}"
printf '%s  %s\n' "$sha256" "$archive" | sha256sum --check --status
tar -xf "$archive" beszel-agent
install -m 0755 beszel-agent /usr/local/bin/beszel-agent
