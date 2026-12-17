#!/bin/bash
# Called by SSM as root after the allowlisted source archive has been extracted.
set -euo pipefail
release=$(cd "$(dirname "$0")/../.." && pwd)
: "${AWS_REGION:?}" "${FOGRADAR_DOMAIN:?}" "${FOGRADAR_SERVICE:?}"
: "${FOGRADAR_APP_LOG_GROUP:?}" "${FOGRADAR_PROXY_LOG_GROUP:?}" "${FOGRADAR_METRIC_LOG_GROUP:?}"
export FOGRADAR_ALLOW_SIMULATION=${FOGRADAR_ALLOW_SIMULATION:-false}
umask 077
python3 - <<'PY'
import json, os
from pathlib import Path
keys = ['AWS_REGION','FOGRADAR_DOMAIN','FOGRADAR_SERVICE','FOGRADAR_APP_LOG_GROUP',
        'FOGRADAR_PROXY_LOG_GROUP','FOGRADAR_ALLOW_SIMULATION']
Path('/opt/fogradar/.env').write_text(''.join(k+'='+os.environ[k]+'\n' for k in keys))
config = {
 'agent': {'metrics_collection_interval':60,'run_as_user':'root'},
 'metrics': {'namespace':'CWAgent','append_dimensions':{'InstanceId':'${aws:InstanceId}'},
   'metrics_collected': {'mem':{'measurement':['mem_used_percent']},
                        'disk':{'measurement':['used_percent'],'resources':['/']}}},
 'logs': {'logs_collected': {'files': {'collect_list': [{
   'file_path':'/opt/fogradar/var/metrics.jsonl',
   'log_group_name':os.environ['FOGRADAR_METRIC_LOG_GROUP'], 'log_stream_name':'{instance_id}',
   'timezone':'UTC'}]}}}}
Path('/opt/aws/amazon-cloudwatch-agent/etc/fogradar.json').write_text(json.dumps(config))
PY
cat > /etc/logrotate.d/fogradar <<'ROTATE'
/opt/fogradar/var/metrics.jsonl {
  daily
  rotate 3
  size 10M
  missingok
  notifempty
  copytruncate
  su 10001 10001
}
ROTATE
/opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a fetch-config -m ec2 -c file:/opt/aws/amazon-cloudwatch-agent/etc/fogradar.json -s
docker compose --env-file /opt/fogradar/.env -f "$release/infrastructure/aws/compose.yml" config --quiet
docker compose --env-file /opt/fogradar/.env -f "$release/infrastructure/aws/compose.yml" up --build -d
ln -sfn "$release" /opt/fogradar/current
