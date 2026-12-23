#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p output
docker compose up -d --wait kafka
docker compose exec -T kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:9092 --create --if-not-exists --topic tanger.sensors --partitions 1 --replication-factor 1
docker compose up -d --build spark
python3 sensors.py --delay 0.2 | docker compose exec -T kafka /opt/kafka/bin/kafka-console-producer.sh --bootstrap-server kafka:9092 --topic tanger.sensors
docker compose ps
