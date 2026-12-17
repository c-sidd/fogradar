#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y docker.io docker-compose-v2 ca-certificates curl python3 logrotate
systemctl enable --now docker
# t3.micro has 1 GiB RAM; a small encrypted-root swap file protects package/image builds.
if ! test -f /swapfile; then
  fallocate -l 1G /swapfile
  chmod 600 /swapfile
  mkswap /swapfile
  swapon /swapfile
  echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi
install -d -m 0755 /opt/fogradar/releases
install -d -m 0750 -o 10001 -g 10001 /opt/fogradar/var
touch /opt/fogradar/bootstrap-ready
