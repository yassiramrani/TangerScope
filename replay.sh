#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 published.py
docker compose up -d --wait kafka
kafka_tool() {
    docker compose exec -T kafka "/opt/kafka/bin/kafka-$1.sh" --bootstrap-server kafka:9092 "${@:2}"
}
topic=tanger.published
kafka_tool topics --create --if-not-exists --topic "$topic" --partitions 1 --replication-factor 1
kafka_tool console-producer --topic "$topic" < output/published.jsonl
kafka_tool console-consumer --topic "$topic" --from-beginning --max-messages 3 --timeout-ms 15000
