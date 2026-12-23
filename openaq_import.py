"""Optional OpenAQ v3 import. Keep station data separate from city summaries."""
import json
import os
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import URLError
from published import OUT


def get_pages(path, **params):
    page = 1
    while True:
        url = "https://api.openaq.org/v3/" + path + "?" + urlencode(dict(params, limit=1000, page=page))
        req = Request(url, headers={"X-API-Key": os.environ["OPENAQ_API_KEY"]})
        with urlopen(req, timeout=30) as response:
            rows = json.load(response)["results"]
        yield from rows
        if len(rows) < 1000:
            break
        page += 1


def collect(fetch=get_pages):
    for site in fetch("locations", coordinates="35.7595,-5.8340", radius=25000):
        for sensor in site["sensors"]:
            if sensor["parameter"]["name"] != "pm25":
                continue
            print(site["name"], sensor["id"])
            path = f"sensors/{sensor['id']}/measurements"
            for sample in fetch(path, datetime_from="2026-12-02T00:00:00Z",
                                datetime_to="2026-12-23T00:00:00Z"):
                yield dict(origin="OpenAQ", location=site["id"], name=site["name"],
                           coordinates=site["coordinates"], provider=site.get("provider"),
                           sensor=sensor["id"], sample=sample)


if __name__ == "__main__":
    if not os.getenv("OPENAQ_API_KEY"):
        raise SystemExit("Clé absente. Consulter le README pour configurer OPENAQ_API_KEY.")
    try:
        records = list(collect())
    except URLError as err:
        raise SystemExit(f"Échec OpenAQ : {err}") from None
    if not records:
        raise SystemExit("Aucune mesure PM2,5 trouvée pour cette période et ce rayon.")
    OUT.mkdir(exist_ok=True)
    (OUT/"openaq.jsonl").write_text("".join(json.dumps(r)+"\n" for r in records))
    print(len(records), "mesures brutes dans output/openaq.jsonl")
