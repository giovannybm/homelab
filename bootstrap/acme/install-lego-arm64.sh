#!/usr/bin/env bash
set -euo pipefail

[[ $(uname -m) == aarch64 && $(uname -s) == Linux ]] || {
  echo 'Este instalador está preparado para Linux ARM64.' >&2
  exit 1
}

version=4.35.2
archive="lego_v${version}_linux_arm64.tar.gz"
sha256=e1f153179098d27ce044aaaa168c0e323d50ae71b0f1a147aa8ae49ac6b14d89
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
curl --fail --silent --show-error --location --retry 2 \
  -o "$archive" "https://github.com/go-acme/lego/releases/download/v${version}/${archive}"
printf '%s  %s\n' "$sha256" "$archive" | sha256sum --check --status
tar -xf "$archive" lego
./lego dnshelp -c cloudflare
install -m 0755 lego /usr/local/bin/lego
