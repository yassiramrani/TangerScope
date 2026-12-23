#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
src=${1:-/tangerscope/stream/20261223T101236Z-847276/sensors.jsonl}
tmp=$(mktemp)
trap 'rm -f "$tmp" "$tmp.raw"' EXIT
docker exec namenode hdfs dfs -cat "$src" > "$tmp.raw"
python3 history.py < "$tmp.raw" > "$tmp"
wc -l < "$tmp"
cluster=(docker compose -f hbase/compose.yaml)
"${cluster[@]}" up -d --build history
for i in {1..60}; do
  if "${cluster[@]}" exec -T history curl -fs localhost:16010/master-status >/dev/null; then
    "${cluster[@]}" exec -T history bash -c 'java -Xmx384m -cp ".:$(bin/hbase classpath)" SensorHistory' < "$tmp"
    exit 0
  fi
  sleep 2
done
"${cluster[@]}" logs --tail 40 history
exit 1
