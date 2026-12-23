"""Independent synthetic benchmark, December 2025 through November 2026 UTC."""
import json
import random
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from statistics import correlation
from sensors import simulate, alert

OUT = Path("output/year")
SEASONS = ("Hiver", "Printemps", "Été", "Automne")


def generate():
    rng = random.Random(123)
    start = datetime(2025, 12, 1, tzinfo=timezone.utc)
    for r in simulate(start, 365*96):
        t = datetime.fromisoformat(r["ts"])
        season = (t.month % 12)//3
        peak = t.hour in (8, 9, 17, 18)
        traffic = max(0, int((45 + 95*peak - 30*(t.hour < 6)) *
                             (0.7 if t.weekday() >= 5 else 1) + rng.gauss(0, 10)))
        r["traffic"] = traffic
        r["season"] = SEASONS[season]
        r["pm25"] = round(r["pm25"] + (6, 2, 0, 3)[season], 1)
        r["alarm"] = int(alert(r))
        yield r


def queries():
    return {
        "year_hourly": Path("year_hourly.sql").read_text(),
        "year_monthly": Path("monthly.sql").read_text().replace("tangerscope.hourly", "year_hourly"),
        "year_seasons": Path("year_seasons.sql").read_text()
    }


def validate(data):
    import calendar
    assert len(data["year_monthly"]) == 48 and len(data["year_seasons"]) == 16
    for row in data["year_monthly"]:
        days = calendar.monthrange(*map(int, row["year_month"].split("-")))[1]
        assert row["readings"] == days*96 and row["hours_seen"] == days*24
        assert 0 <= row["score"] <= 100
    assert sum(r["samples"] for r in data["year_seasons"]) == 140160


def render(data, engine):
    validate(data)
    doc = Path("year.html").read_text().replace("__ENGINE__", engine).replace(
        "__DATA__", json.dumps(data, ensure_ascii=False))
    (OUT / "TangerYear.html").write_text(doc)


class Corr:
    def __init__(self):
        self.x, self.y = [], []

    def step(self, x, y):
        self.x.append(x)
        self.y.append(y)

    def finalize(self):
        return correlation(self.x, self.y)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.create_aggregate("corr", 2, Corr)
    db.create_function("least", 2, min)
    db.create_function("greatest", 2, max)
    db.execute("create table year_raw(district,ts,season,pm25,noise,ph,traffic,alarm)")
    with (OUT/"sensors.jsonl").open("w") as f:
        for r in generate():
            print(json.dumps(r,ensure_ascii=False), file=f)
            db.execute("insert into year_raw values(:district,:ts,:season,:pm25,:noise,:ph,:traffic,:alarm)", r)
    data = {}
    for name, query in queries().items():
        db.execute("create table "+name+" as "+query)
        if name != "year_hourly":
            data[name] = [dict(row) for row in db.execute("select * from "+name)]
    render(data, "Calcul local · SQLite")
    print("140 160 mesures • 48 indices • 16 bilans saisonniers")
