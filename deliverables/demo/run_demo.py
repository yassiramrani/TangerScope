#!/usr/bin/env python3
"""
Démonstration interactive autonome de TangerScope (sans Docker, sans tzdata, sans réseau).

Exécution :
    python deliverables/demo/run_demo.py
    python deliverables/demo/run_demo.py --auto        # Sans pauses interactives
    python deliverables/demo/run_demo.py --open        # Ouvre aussi le tableau de bord HTML
    python deliverables/demo/run_demo.py --step 2        # Lance une seule étape (1 à 6)
"""
from __future__ import annotations

import argparse
import json
import sys
import webbrowser
import zoneinfo
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

# Permet l'exécution sur Windows sans le paquet externe `tzdata`
_orig_zoneinfo = zoneinfo.ZoneInfo


def _safe_zoneinfo(key: str):
    try:
        return _orig_zoneinfo(key)
    except zoneinfo.ZoneInfoNotFoundError:
        if key == "Africa/Casablanca":
            return timezone.utc
        raise


zoneinfo.ZoneInfo = _safe_zoneinfo

from sensors import UNITS, alert, clean, simulate  # noqa: E402
from stream import classify  # noqa: E402


# Force UTF-8 sur la console Windows si nécessaire
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DASHBOARD = ROOT / "docs" / "TangerScope-Dashboard.html"


def banner(num: int, title: str) -> None:
    line = "=" * 72
    print(f"\n{line}\n  ÉTAPE {num}/6 — {title}\n{line}")


def pause(auto: bool) -> None:
    if not auto:
        try:
            input("\n  [Appuyez sur Entrée pour continuer...] ")
        except EOFError:
            pass


def load_snapshot() -> dict:
    html = DASHBOARD.read_text(encoding="utf-8")
    data, _ = json.JSONDecoder().raw_decode(html.split("const D=", 1)[1])
    return data


def step_1_validation() -> None:
    banner(1, "Génération d'un message JSON et contrôle de qualité (clean)")
    sample = next(simulate(datetime(2026, 11, 1, 8, tzinfo=timezone.utc), 1))
    print("Message valide généré pour Mghogha (TNG-01) :")
    print(json.dumps(sample, ensure_ascii=False, indent=2))

    print("\nTests de robustesse de classify() (utilisé par Spark Streaming) :")
    tests = [
        ("Message valide (pic 08 h)", json.dumps(sample, ensure_ascii=False)),
        ("Mauvaise unité (mg/m³)", json.dumps({**sample, "units": {**UNITS, "pm25": "mg/m³"}})),
        ("pH impossible (15.0)", json.dumps({**sample, "ph": 15.0})),
        ("Bruit négatif (-5.0)", json.dumps({**sample, "noise": -5.0})),
        ("Station / quartier incohérent", json.dumps({**sample, "station": "TNG-02"})),
        ("PM2,5 sous forme de texte", json.dumps({**sample, "pm25": "94.6"})),
        ("PM2,5 = NaN", json.dumps({**sample, "pm25": float("nan")})),
        ("JSON corrompu", "{invalide"),
    ]
    for label, payload in tests:
        print(f"  - {label:<34s} -> {classify(payload)}")


def step_2_spike_vs_average() -> None:
    banner(2, "Le cas clé : pic à 08 h vs moyenne horaire (pourquoi le streaming ?)")
    rows = list(simulate(datetime(2026, 11, 1, 8, tzinfo=timezone.utc), 4))
    mg_hour = [r for r in rows if r["district"] == "Mghogha"]
    print(f"  {'Heure UTC':<12s} {'PM2,5 (µg/m³)':>14s} {'Bruit (dB)':>12s} {'pH':>8s} {'Statut':>10s}")
    print("  " + "-" * 60)
    for r in mg_hour:
        status = "ALERTE" if alert(r) else "normal"
        print(f"  {r['ts'][11:16]:<12s} {r['pm25']:>14.1f} {r['noise']:>12.1f} {r['ph']:>8.2f} {status:>10s}")

    pm_avg = mean(r["pm25"] for r in mg_hour)
    db_avg = mean(r["noise"] for r in mg_hour)
    ph_avg = mean(r["ph"] for r in mg_hour)
    print("  " + "-" * 60)
    print(f"  {'Moy. 08 h':<12s} {pm_avg:>14.2f} {db_avg:>12.2f} {ph_avg:>8.2f} {'MANQUÉE' if not (pm_avg > 75 and db_avg > 70) else 'ALERTE':>10s}")

    print("\nConclusion :")
    print("  Règle : PM2,5 > 75 µg/m³ ET bruit > 70 dB sur le MÊME relevé (strictement).")
    print("  À 08 h 00, le dépassement est réel (94,6 µg/m³ et 77,6 dB).")
    print("  Sur la moyenne horaire (60,45 µg/m³), l'alerte aurait DISPARU !")

    full_day = list(simulate(datetime(2026, 11, 1, 8, tzinfo=timezone.utc), 96))
    counts = Counter(classify(json.dumps(r, ensure_ascii=False)) for r in full_day)
    print(f"\nRejeu complet du flux 24 h : {len(full_day)} messages -> {dict(counts)}")


def step_3_hbase_key() -> None:
    banner(3, "HBase : retrouver la dernière mesure avec une clé inversée")
    rows = list(simulate(datetime(2026, 11, 1, 8, tzinfo=timezone.utc), 96))
    mg = [r for r in rows if r["station"] == "TNG-01"]
    keyed = []
    for r in mg:
        ms = int(datetime.fromisoformat(r["ts"]).timestamp() * 1000)
        key = f"{r['station']}#{(2**63 - 1 - ms):019d}"
        keyed.append((key, r))
    keyed.sort(key=lambda pair: pair[0])

    print("Principe : clé = station#(2^63 - 1 - timestamp_ms) sur 19 chiffres.")
    print("Plus la mesure est récente, plus le suffixe est petit -> elle apparaît EN PREMIER !\n")
    print(f"  {'Rang':<6s} {'Clé HBase':<30s} {'Date UTC':<20s} {'PM2,5':>7s} {'Bruit':>7s}")
    print("  " + "-" * 74)
    for i in (0, 1, 2, len(keyed) - 2, len(keyed) - 1):
        k, r = keyed[i]
        print(f"  #{i+1:<5d} {k:<30s} {r['ts'][:16].replace('T', ' '):<20s} {r['pm25']:>7.1f} {r['noise']:>7.1f}")
        if i == 2:
            print("  ...")
    print("\nScan par préfixe 'TNG-01#' -> la 1re ligne renvoyée est immédiatement la plus récente.")


def step_4_annual_score(data: dict) -> None:
    banner(4, f"Bilan annuel (140 160 mesures) · {data['engine']}")
    nov = sorted(
        [r for r in data["year_monthly"] if r["year_month"] == "2026-11"],
        key=lambda r: -r["score"],
    )
    print("Classement de novembre 2026 (720 h / 2 880 mesures par quartier) :\n")
    print(f"  {'Quartier':<14s} {'PM2,5':>8s} {'Bruit':>8s} {'pH':>7s} {'Alertes':>8s} {'Indice /100':>12s}")
    print("  " + "-" * 62)
    for r in nov:
        print(
            f"  {r['district']:<14s} {r['pm25_avg']:>8.3f} {r['noise_avg']:>8.3f} "
            f"{r['ph_avg']:>7.3f} {r['alerts']:>8d} {r['score']:>12.1f}"
        )

    mg = next(r for r in nov if r["district"] == "Mghogha")
    p_air = min(1.0, mg["pm25_avg"] / 75.0)
    p_db = min(1.0, max(0.0, (mg["noise_avg"] - 40.0) / 40.0))
    p_ph = min(1.0, abs(mg["ph_avg"] - 7.0) / 2.0)
    score_check = 100 * (1 - (p_air + p_db + p_ph) / 3)
    print("\nVérification manuelle de l'indice pour Mghogha (novembre 2026) :")
    print(f"  p_air   = min(1, {mg['pm25_avg']:.3f} / 75)          = {p_air:.3f}")
    print(f"  p_bruit = min(1, ({mg['noise_avg']:.3f} - 40) / 40)  = {p_db:.3f}")
    print(f"  p_pH    = min(1, |{mg['ph_avg']:.3f} - 7| / 2)       = {p_ph:.3f}")
    print(f"  Score   = 100 × (1 - ({p_air:.3f}+{p_db:.3f}+{p_ph:.3f})/3) = {score_check:.1f} / 100")

    print("\nCorrélations trafic (Pearson) à Mghogha par saison :")
    for season in ("Hiver", "Printemps", "Été", "Automne"):
        r = next(x for x in data["year_seasons"] if x["district"] == "Mghogha" and x["season"] == season)
        print(
            f"  {season:<10s} : PM2,5={r['pm']:>5.2f} µg/m³ | "
            f"r(trafic, air)={r['air_r']:.3f} | r(trafic, bruit)={r['noise_r']:.3f}"
        )


def step_5_who(data: dict) -> None:
    banner(5, "Comparaison aux repères OMS 2021 (PM2,5, jours UTC complets)")
    print("Repères OMS : moyenne annuelle <= 5 µg/m³ | P99 (24 h) <= 15 µg/m³ (rang 362 / 365).\n")
    print(f"  {'Quartier':<14s} {'Moy. annuelle':>14s} {'P99 (24 h)':>12s} {'Jours > 15':>12s} {'Statut OMS':>14s}")
    print("  " + "-" * 70)
    for r in data["oms"]:
        status = "2 repères >" if (r["annual_high"] and r["p99_high"]) else "OK"
        print(
            f"  {r['district']:<14s} {r['annual']:>11.2f} µg {r['p99']:>9.2f} µg "
            f"{r['above15']:>5d} / {r['days']:<4d} {status:>14s}"
        )
    print("\nPoint clé pour le jury :")
    print("  Même Marshan (meilleur score de novembre : 83,8/100, 0 alerte combinée)")
    print("  dépasse les 2 repères OMS (14,24 µg/m³ en moyenne et 105 jours > 15 µg/m³) !")


def step_6_published(data: dict) -> None:
    banner(6, "Sources publiques réelles (séparées des simulations)")
    air = [r for r in data["published"] if r["domain"] == "air"]
    full = [r["pm25_ug_m3"] for r in air if r["complete"]]
    water = [r for r in data["published"] if r["domain"] == "water"]
    noise = next(r for r in data["published"] if r["domain"] == "noise")

    print(f"  - Air (CERNS, 2–22 déc. 2026)     : {len(air)} jours dont {len(full)} complets (24 h)")
    print(f"    Moyenne des 17 jours complets   : {mean(full):.2f} µg/m³ (jours incomplets exclus)")
    print(f"  - Eau (Amendis Tanger, 2024)      : {len(water)} plages annuelles du réseau (pH : 6,7 – 8,0)")
    print(f"  - Bruit (Aéroport Ibn Battouta)   : {noise['LAeq_dBA']} dB(A) le 25 oct. 2024 (5 min 55 s)")
    print("\nRègle d'intégrité : ne JAMAIS joindre ces sources sur le simple nom « Tanger »")
    print("ni les injecter dans le score des quartiers simulés.")

    print("\nCommandes du pipeline complet Docker (hors ligne -> cluster) :")
    print("  1. bash live.sh          # Kafka + Spark Streaming (384 mesures)")
    print("  2. bash check-hdfs.sh    # Archivage + contrôle octet-par-octet HDFS")
    print("  3. bash batch.sh         # Spark Batch -> Parquet (96 h / 8 j)")
    print("  4. bash hive.sh <batch>  # Tables externes + vue monthly.sql")
    print("  5. bash hbase.sh <src>   # Historique HBase avec clé inversée")
    print("  6. bash year.sh          # Scénario annuel HDFS + Spark SQL + Hive")


def main() -> None:
    parser = argparse.ArgumentParser(description="Démo interactive TangerScope")
    parser.add_argument("--auto", action="store_true", help="Enchaîne sans pause")
    parser.add_argument("--open", action="store_true", help="Ouvre le tableau de bord HTML")
    parser.add_argument("--step", type=int, choices=range(1, 7), help="Exécute une seule étape")
    args = parser.parse_args()

    print("\n" + "*" * 72)
    print("  TANGERSCOPE — DÉMONSTRATION INTERACTIVE (EMSI TANGER · BIG DATA)")
    print("  Données simulées et sources publiques strictement séparées")
    print("*" * 72)

    data = load_snapshot()
    steps = [
        lambda: step_1_validation(),
        lambda: step_2_spike_vs_average(),
        lambda: step_3_hbase_key(),
        lambda: step_4_annual_score(data),
        lambda: step_5_who(data),
        lambda: step_6_published(data),
    ]

    if args.step:
        steps[args.step - 1]()
    else:
        for i, fn in enumerate(steps):
            fn()
            if i < len(steps) - 1:
                pause(args.auto)

    if args.open and DASHBOARD.exists():
        print(f"\nOuverture du tableau de bord : {DASHBOARD}")
        webbrowser.open(DASHBOARD.as_uri())

    print("\nDémo terminée. Tableau de bord autonome :", DASHBOARD)


if __name__ == "__main__":
    main()
