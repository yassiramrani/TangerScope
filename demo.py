import csv
import json
from pathlib import Path
from collections import defaultdict
from datetime import datetime
from statistics import mean
from sensors import simulate, clean, alert, UNITS, TZ

OUT = Path("output")


def aggregate(rows, width):
    groups = defaultdict(list)
    for r in rows:
        groups[r["district"], r["ts"][:width]].append(r)
    for (district, period), readings in groups.items():
        avg = {k: round(mean(r[k] for r in readings), 2) for k in UNITS}
        # Illustrative teaching scale only.
        penalties = [min(1, avg["pm25"]/75), min(1, max(0, (avg["noise"]-40)/40)),
                     min(1, abs(avg["ph"]-7)/2)]
        yield dict(district=district, period=period, n=len(readings), **avg,
                   alerts=sum(map(alert, readings)), score=round(100*(1-mean(penalties)), 1))


def run():
    OUT.mkdir(exist_ok=True)
    rows = []
    seen = set()
    with (OUT/"raw.jsonl").open("w") as raw:
        for item in simulate(datetime(2026, 11, 1, tzinfo=TZ), 30*96):
            print(json.dumps(item, ensure_ascii=False), file=raw)
            r = clean(item)
            if r and (r["station"], r["ts"]) not in seen:
                rows.append(r)
                seen.add((r["station"], r["ts"]))
    alerts = list(filter(alert, rows))
    with (OUT/"alerts.jsonl").open("w") as f:
        for item in alerts:
            print(json.dumps(item, ensure_ascii=False), file=f)
    tables = {}
    for name, width in [("hourly", 13), ("daily", 10), ("monthly", 7)]:
        data = tables[name] = list(aggregate(rows, width))
        with (OUT/f"{name}.csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)
    payload = dict(month=tables["monthly"], hours=tables["hourly"][:96], alerts=alerts)
    page = Path("template.html").read_text().replace("__DATA__", json.dumps(payload))
    (OUT/"TangerScope.html").write_text(page)
    print(len(rows), "mesures •", len(alerts), "alertes •", OUT/"TangerScope.html")


if __name__ == "__main__":
    run()
