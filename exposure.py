"""PM2.5, synthetic UTC year. 96 equally spaced observations per station-day."""
from collections import defaultdict
from datetime import date, datetime, timezone
from decimal import Decimal
from math import ceil
import json
from pathlib import Path
from sensors import clean, ZONES

FIRST = date(2025, 12, 1)
END = date(2026, 12, 1)
DAYS = (END - FIRST).days
ROOT = Path(__file__).resolve().parent


def daily(slots):
    if set(slots) != set(range(96)):
        return None
    return sum(slots.values(), Decimal(0)) / 96


def summary(lines):
    obs = defaultdict(dict)
    for line in lines:
        r = json.loads(line)
        if clean(r) is None:
            raise ValueError("Invalid measurement")
        t = datetime.fromisoformat(r["ts"]).astimezone(timezone.utc)
        if not FIRST <= t.date() < END or t.minute % 15 or t.second or t.microsecond:
            raise ValueError("Unexpected time slot")
        day = obs[r["district"], t.date()]
        slot = t.hour*4 + t.minute//15
        v = Decimal(str(r["pm25"]))
        if day.setdefault(slot, v) != v:
            raise ValueError("Conflicting PM2.5 readings")
    result = []
    for district in ZONES:
        means = sorted(x for (z, d), slots in obs.items() if z == district
                       and (x := daily(slots)) is not None)
        if len(means) != DAYS:
            raise ValueError(f"{district}: {len(means)}/{DAYS} jours complets")
        annual = sum(means)/DAYS
        p99 = means[ceil(.99*DAYS)-1]
        result.append(dict(district=district,days=DAYS,annual=round(float(annual),2),
                           p99=round(float(p99),2),above15=sum(x>15 for x in means),
                           annual_high=annual>5,p99_high=p99>15))
    return result


if __name__ == "__main__":
    with (ROOT/"output/year/sensors.jsonl").open() as f:
        scores = summary(f)
    print(json.dumps(scores,ensure_ascii=False,indent=2))
