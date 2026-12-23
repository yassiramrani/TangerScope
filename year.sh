#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 year.py
image=$(docker compose images -q spark | head -1)
test -n "$image"
dest="/tangerscope/year/$(date -u +%Y%m%dT%H%M%SZ)-$$"
docker exec namenode hdfs dfs -mkdir -p "$dest"
docker exec -i namenode hdfs dfs -Ddfs.replication=1 -put - "$dest/sensors.jsonl" < output/year/sensors.jsonl
docker run --rm --network hadoop-docker_default -w /catalog \
  -v tangerscope_hive_catalog:/catalog -v "$PWD:/project:ro" -v "$PWD/output/year:/catalog/output/year" \
  "$image" bash -ec 'for f in year_hourly.sql year_seasons.sql monthly.sql year.html; do ln -sf "/project/$f" "$f"; done
  spark-submit --master "local[2]" --conf spark.hadoop.dfs.replication=1 --py-files /project/year.py,/project/sensors.py /project/year_spark.py "$1"' bash "hdfs://namenode:9000$dest/sensors.jsonl"
echo "Archive HDFS : $dest"
