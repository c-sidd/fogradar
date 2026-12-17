#!/bin/bash
set -euo pipefail
release=$(cd "$(dirname "$0")/../.." && pwd)
export FOGRADAR_PUBLIC_IP=${1:?public IPv4 required}
python3 - <<'PY'
import ipaddress,os
from pathlib import Path
address=ipaddress.IPv4Address(os.environ['FOGRADAR_PUBLIC_IP'])
if not address.is_global: raise ValueError('Global IPv4 required')
Path('/opt/fogradar/.env').write_text(f'FOGRADAR_PUBLIC_IP={address}\nFOGRADAR_SIMULATION_ONLY=true\n')
PY
chmod 600 /opt/fogradar/.env
install -d -m 0750 -o 10001 -g 10001 /opt/fogradar/var
cat > /etc/logrotate.d/fogradar <<'ROTATE'
/opt/fogradar/var/metrics.jsonl {
  daily
  rotate 2
  size 5M
  missingok
  notifempty
  copytruncate
  su 10001 10001
}
ROTATE
docker compose --env-file /opt/fogradar/.env -f "$release/infrastructure/aws/minimal-compose.yml" config --quiet
docker compose --env-file /opt/fogradar/.env -f "$release/infrastructure/aws/minimal-compose.yml" up --build -d
ln -sfn "$release" /opt/fogradar/current
