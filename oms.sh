#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
docker compose run --rm --no-deps -v "$PWD:/src:ro" spark spark-submit --master 'local[2]' \
 --conf spark.sql.shuffle.partitions=4 --packages org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.5 \
 --py-files /src/sensors.py,/src/exposure.py /src/oms_stream.py
