"""Build a portable snapshot. No Docker or network needed to explore it."""
import json
from pathlib import Path
from published import events
from sensors import clean, alert
from year import validate

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"


def build():
    html = (OUT/"year/TangerYear.html").read_text()
    data, _ = json.JSONDecoder().raw_decode(html.split("const data=", 1)[1])
    validate(data)
    from exposure import summary
    with (OUT/"year/sensors.jsonl").open() as f:
        data["oms"] = summary(f)
    data["engine"] = "Spark SQL · Hive · HDFS" if "Spark SQL · Catalogue Hive · HDFS" in html else "SQLite · calcul local"
    data["published"] = list(events())
    rows = {}
    for folder in ("normal", "alert"):
        for file in (OUT/"stream"/f"status={folder}").glob("part-*"):
            for line in file.read_text().splitlines():
                r = json.loads(line)
                if clean(r) is None or alert(r) != (folder == "alert"):
                    raise ValueError(f"Classification incohérente dans {file}")
                key = r["station"], r["ts"]
                r["alarm"] = alert(r)
                if key in rows and rows[key] != r:
                    raise ValueError(f"Conflit {key}")
                rows[key] = r
    if not rows:
        raise ValueError("Aucune sortie de streaming. Exécuter live.sh.")
    data["stream"] = [rows[k] for k in sorted(rows, reverse=True)]
    payload = json.dumps(data, ensure_ascii=False).replace("<", r"\u003c")
    page = (ROOT/"dashboard.html").read_text().replace("__PAYLOAD__", payload)
    (OUT/"TangerScope-Dashboard.html").write_text(page)
    print(data["engine"], len(data["year_monthly"]), len(rows), len(data["published"]))


if __name__ == "__main__":
    build()
