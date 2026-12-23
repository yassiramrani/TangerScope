"""Prepare validated HBase row keys in reverse chronological order."""
import json
import sys
from datetime import datetime
from sensors import clean


def prepare(lines):
    rows = {}
    for line in lines:
        raw = json.loads(line)
        if clean(raw) is None:
            raise ValueError("Mesure invalide")
        ms = int(datetime.fromisoformat(raw["ts"]).timestamp() * 1000)
        key = f"{raw['station']}#{2**63 - 1 - ms:019d}"
        if key in rows and rows[key] != raw:
            raise ValueError("Conflit : " + key)
        rows[key] = raw
    if not rows:
        raise ValueError("Archive vide")
    for key in sorted(rows):
        print(key, json.dumps(rows[key], ensure_ascii=False, sort_keys=True), sep="\t")


if __name__ == "__main__":
    prepare(sys.stdin)
