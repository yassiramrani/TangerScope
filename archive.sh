#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
test -s output/raw.jsonl || python3 demo.py
dst="/tangerscope/simulation/$(date -u +%Y%m%dT%H%M%SZ)"
docker exec namenode hdfs dfs -mkdir -p "$dst"
for file in output/raw.jsonl output/alerts.jsonl output/{hourly,daily,monthly}.csv; do
  docker exec -i namenode hdfs dfs -put - "$dst/${file##*/}" < "$file"
done
docker exec namenode hdfs dfs -ls "$dst"
