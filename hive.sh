#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
batch=${1:-20261223T101419Z-859604}
[[ "$batch" =~ ^[0-9]{8}T[0-9]{6}Z-[0-9]+$ ]] || exit 2
image=$(docker compose images -q spark | head -1)
test -n "$image"
for table in hourly daily; do
  docker exec namenode hdfs dfs -test -e "/tangerscope/batch/$batch/$table/_SUCCESS" ||
    { echo "Lot absent ou incomplet : $batch/$table"; exit 1; }
done
docker run --rm --network hadoop-docker_default -w /catalog \
  -v tangerscope_hive_catalog:/catalog -v "$PWD/hive_job.py:/app/hive_job.py:ro" \
  -v "$PWD/monthly.sql:/app/monthly.sql:ro" \
  "$image" spark-submit --master 'local[2]' --conf spark.hadoop.dfs.replication=1 \
  /app/hive_job.py "$batch"
