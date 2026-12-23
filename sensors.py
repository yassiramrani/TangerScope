"""Synthetic, co-located readings. One record per station and time slot."""
import json
import math
import random
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

ZONES = {"Mghogha": 34, "Centre-ville": 22, "Malabata": 14, "Marshan": 8}
UNITS = {"pm25": "µg/m³", "noise": "dB", "ph": "pH"}
TZ = ZoneInfo("Africa/Casablanca")


def simulate(start, steps, seed=42):
    rng = random.Random(seed)
    for i in range(steps):
        t = start + timedelta(minutes=15*i)
        for j, (district, base) in enumerate(ZONES.items()):
            rush = t.hour in (8, 9, 17, 18)
            spike = j == 0 and t.hour == 8 and t.minute == 0
            yield dict(station=f"TNG-{j+1:02}", district=district,
                       ts=t.isoformat(), units=UNITS.copy(),
                       pm25=round(base + 12*rush + rng.uniform(-6, 9) + 45*spike, 1),
                       noise=round(42 + base*.6 + 13*rush + rng.uniform(-4, 5)
                                   - 7*(t.hour < 6) + 6*spike, 1),
                       ph=round(7.2 + .3*math.sin(i/13) + rng.uniform(-.25,.25), 2))


def clean(row):
    if not isinstance(row, dict) or row.get("units") != UNITS:
        return None
    try:
        t = datetime.fromisoformat(row["ts"])
        if t.tzinfo is None or row["station"] != f"TNG-{list(ZONES).index(row['district'])+1:02}":
            return None
        if any(type(row[k]) not in (int, float) for k in UNITS):
            return None
        if not (0 <= row["pm25"] <= 5000 and 0 <= row["noise"] <= 200 and 0 <= row["ph"] <= 14):
            return None
        return {**row, "ts": t.astimezone(TZ).isoformat()}
    except (KeyError, TypeError, ValueError, OverflowError):
        return None


def alert(r):
    return r["pm25"] > 75 and r["noise"] > 70


if __name__ == "__main__":
    import argparse
    import time
    parser = argparse.ArgumentParser()
    parser.add_argument("--steps", type=int, default=96)
    parser.add_argument("--delay", type=float, default=0)
    args = parser.parse_args()
    for record in simulate(datetime(2026, 11, 1, 8, tzinfo=TZ), args.steps):
        print(json.dumps(record, ensure_ascii=False), flush=True)
        time.sleep(args.delay)
