"""Build an offline report and replayable JSON Lines from the source extracts."""
import csv
import json
from pathlib import Path
from statistics import mean
from html import escape

DATA = Path(__file__).parent / "data"
OUT = DATA.parent / "output"


def events():
    urls = json.loads((DATA / "sources.json").read_text())
    for topic, scope, grain, fields in [
        ("noise", "Tanger Ibn Battouta", "interval", ["LAeq_dBA"]),
        ("water", "Amendis Tanger", "annual_range", ["low", "high"]),
        ("air", "Tanger", "daily_summary", ["pm25_ug_m3", "hours", "stations"]),
    ]:
        with (DATA / f"{topic}.csv").open() as f:
            for row in csv.DictReader(f):
                for field in fields:
                    row[field] = int(row[field]) if field in ("hours", "stations") else float(row[field])
                if topic == "air":
                    row["complete"] = row["hours"] == 24
                yield dict(origin="published", domain=topic, scope=scope, grain=grain,
                           source=urls[topic], **row)


def report(records):
    air = [r for r in records if r["domain"] == "air"]
    water = [r for r in records if r["domain"] == "water"]
    noise = next(r for r in records if r["domain"] == "noise")
    full = [r["pm25_ug_m3"] for r in air if r["complete"]]
    bars = ""
    for r in air:
        value = r["pm25_ug_m3"]
        color = "#13796d" if r["complete"] else "#d47832"
        bars += f"""<div class="bar"><span>{value:g}</span>
        <i style="height:{value*10}px;background:{color}"></i>
        {r['date'][-2:]}<small>{r['hours']}h</small></div>"""
    table = "".join(f"<tr><td>{escape(r['parameter'])}</td><td>{r['low']:g} – {r['high']:g}</td><td>{r['unit']}</td></tr>" for r in water)
    return f"""<!doctype html><html lang="fr"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TangerScope · Sources publiques</title>
<style>
body{{font:16px system-ui;color:#153e3c;background:#f1f5f1;margin:auto;padding:4%;max-width:1000px}}
h1{{font-size:clamp(32px,5vw,54px);letter-spacing:-2px;margin:12px 0}}
p{{line-height:1.6}} section{{background:white;padding:24px;border-radius:18px;margin:15px 0}}
a,b{{color:#107063}} h2{{margin:0 0 12px;font-size:21px}}
.chart{{display:flex;align-items:end;overflow:auto;gap:6px;padding:18px 0}}
.bar{{flex:1;text-align:center;min-width:35px;font-size:13px}}
i,small{{display:block}}i{{margin:6px 3px;border-radius:5px 5px 0 0}}
small{{color:#5c7272}}main{{display:grid;grid-template-columns:1fr 1fr;gap:15px}}
td{{border-bottom:1px solid #eee;padding:6px}}table{{width:100%;margin-bottom:18px}}
strong{{display:block;font-size:36px}}@media(max-width:700px){{main{{display:block}}}}
</style><b>TangerScope &nbsp; / &nbsp; Sources publiques</b>
<h1>Tanger en chiffres</h1>
<p>Trois sources à des échelles différentes. Aucun indice par quartier ni alerte combinée ne peut être déduit de ces données.</p>
<section><h2>Air · PM2,5 du 2 au 22 décembre 2026</h2>
<strong>{mean(full):.2f} µg/m³</strong>Moyenne des {len(full)} journées couvrant 24 h
<div class="chart">{bars}</div>
<p>Les barres orange représentent les jours incomplets, exclus de la moyenne. Les chiffres sous les dates indiquent les heures couvertes. Le nombre de stations varie selon le jour.</p>
<a href="{air[0]['source']}">CERNS · Synthèses journalières de Tanger</a></section>
<main><section><h2>Eau · Réseau Amendis en 2024</h2>
<table><tr><th>Paramètre</th><th>Plage annuelle</th><th>Unité</th></tr>{table}</table>
<a href="{water[0]['source']}">Amendis Tanger · Résultats 2024</a></section>
<section><h2>Bruit · Aéroport Ibn Battouta</h2><strong>{noise['LAeq_dBA']} dB(A)</strong>
<p>Niveau sonore équivalent du 25 octobre 2024, de 13 h 08 min 58 s à 13 h 14 min 53 s.</p>
<p>Cette mesure de 5 min 55 s caractérise uniquement cet intervalle sur le site étudié.</p>
<a href="{noise['source']}">Étude d’impact · Annexe acoustique</a></section></main></html>"""


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    records = list(events())
    (OUT / "published.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False)+"\n" for r in records))
    (OUT / "TangerSources.html").write_text(report(records))
    print(len(records), "entrées publiées • output/TangerSources.html")
