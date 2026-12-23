#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export LC_ALL=C
image=$(docker compose images -q spark | head -1)
[[ -n "$image" ]] || { echo "Image Spark introuvable"; exit 1; }
src=$(docker exec namenode hdfs dfs -ls '/tangerscope/stream/*/sensors.jsonl' | awk '$1 ~ /^-/ {print $NF}' | sort | tail -1)
[[ "$src" == /tangerscope/stream/*/sensors.jsonl ]] || { echo "Archive absente. Lancer bash check-hdfs.sh"; exit 1; }
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
docker exec namenode hdfs dfs -cat "$src" | sort > "$tmp/hdfs"
sort output/stream/status=*/part-* > "$tmp/local"
test -s "$tmp/hdfs"
cmp "$tmp/hdfs" "$tmp/local" || { echo "Archive différente du flux local. Vérifier avant de poursuivre."; exit 1; }
echo "HDFS vérifié : $(wc -l < "$tmp/hdfs") lignes dans $src"
dest="/tangerscope/batch/$(date -u +%Y%m%dT%H%M%SZ)-$$"
docker run --rm --network hadoop-docker_default \
  -v "$PWD/batch.py:/app/batch.py:ro" -v "$PWD/sensors.py:/app/sensors.py:ro" \
  "$image" spark-submit --master 'local[2]' --conf spark.hadoop.dfs.replication=1 \
  --py-files /app/sensors.py /app/batch.py "hdfs://namenode:9000$src" "hdfs://namenode:9000$dest"
echo "Résultats HDFS : $dest"
