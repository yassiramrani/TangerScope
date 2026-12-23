#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
base="$HOME/Desktop/hadoop-docker/docker-compose.yml"
cluster=(docker compose -p hadoop-docker -f "$base" -f "$PWD/hadoop.override.yaml")
if [[ ${1:-} == --repair ]]; then
  for node in namenode datanode; do
    project=$(docker inspect -f '{{index .Config.Labels "com.docker.compose.project"}}' "$node")
    [[ $project == hadoop-docker ]] || { echo "Projet inattendu : $project"; exit 1; }
  done
  "${cluster[@]}" up -d namenode datanode
fi
report=""
for attempt in {1..12}; do
  if report=$(docker exec namenode hdfs dfsadmin -report 2>/dev/null) && grep -Eq 'Live datanodes \([1-9]' <<< "$report" && grep -Eq 'DFS Remaining: +[1-9]' <<< "$report"; then
    break
  fi
  sleep 3
done
if ! grep -Eq 'Live datanodes \([1-9]' <<< "$report" || ! grep -Eq 'DFS Remaining: +[1-9]' <<< "$report"; then
  echo "HDFS indisponible"
  for node in namenode datanode; do
    echo "$node fs.defaultFS"
    docker exec "$node" hdfs getconf -confKey fs.defaultFS || true
    docker logs --tail 12 "$node" 2>&1 || true
  done
  exit 1
fi
grep -E 'Live datanodes|DFS Remaining:' <<< "$report"
timeout 60 docker exec namenode hdfs dfsadmin -safemode wait
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
shopt -s nullglob
files=(output/stream/status=*/part-*)
(( ${#files[@]} )) || { echo "Aucune sortie Spark"; exit 1; }
cat "${files[@]}" > "$tmp/sensors.jsonl"
test -s "$tmp/sensors.jsonl"
dest="/tangerscope/stream/$(date -u +%Y%m%dT%H%M%SZ)-$$"
docker exec namenode hdfs dfs -mkdir -p "$dest"
docker exec -i namenode hdfs dfs -Ddfs.replication=1 -put - "$dest/sensors.jsonl" < "$tmp/sensors.jsonl"
docker exec namenode hdfs dfs -cat "$dest/sensors.jsonl" > "$tmp/readback"
cmp "$tmp/sensors.jsonl" "$tmp/readback"
echo "HDFS OK — $(wc -l < "$tmp/readback") lignes vérifiées dans $dest/sensors.jsonl"
