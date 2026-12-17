#!/bin/bash
set -euo pipefail
dnf install -y docker amazon-cloudwatch-agent awscli-2 tar gzip
systemctl enable --now docker
install -d -m 0755 /usr/local/lib/docker/cli-plugins
compose_url=https://github.com/docker/compose/releases/download/v2.39.4
asset=docker-compose-linux-x86_64
cd /tmp
curl --retry 3 -fsSLO "$compose_url/$asset"
curl --retry 3 -fsSLO "$compose_url/$asset.sha256"
sha256sum -c "$asset.sha256"
install -m 0755 "$asset" /usr/local/lib/docker/cli-plugins/docker-compose
buildx_url=https://github.com/docker/buildx/releases/download/v0.28.0
buildx_asset=buildx-v0.28.0.linux-amd64
curl --retry 3 -fsSLO "$buildx_url/$buildx_asset"
curl --retry 3 -fsSL "$buildx_url/checksums.txt" -o buildx-checksums.txt
sha256sum --ignore-missing -c buildx-checksums.txt
install -m 0755 "$buildx_asset" /usr/local/lib/docker/cli-plugins/docker-buildx
install -d -m 0755 /opt/fogradar/releases
install -d -m 0750 -o 10001 -g 10001 /opt/fogradar/var
touch /opt/fogradar/bootstrap-ready
