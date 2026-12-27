# Scénario de démonstration — TangerScope (EMSI Tanger)

Ce dossier contient tout ce qu'il faut pour réussir une démonstration **fluide, sans risque et reproductible** — même sans connexion Internet ni Docker.

---

## Option A : Démo terminal autonome (recommandée en direct)

Exécutez le script interactif (fonctionne sur Windows, macOS et Linux sans Docker) :

```bash
python deliverables/demo/run_demo.py
```

Options utiles :
- `--auto` : enchaîne les 6 étapes sans appuyer sur Entrée
- `--open` : ouvre automatiquement [docs/TangerScope-Dashboard.html](../../docs/TangerScope-Dashboard.html)
- `--step 2` : rejoue uniquement l'étape voulue (`1` à `6`)

Ce que montre le script :
1. **Validation (`clean()` / `classify()`)** — rejette mauvaises unités, `pH = 15`, bruit négatif, `NaN`, JSON corrompu, incohérence station/quartier.
2. **Pic de 08 h vs moyenne horaire** — montre les 4 mesures de Mghogha (`94,6` puis `40,4`, `54,4`, `52,4`) et pourquoi la moyenne (`60,45 µg/m³`) masque l'alerte.
3. **Clé inversée HBase** — génère les clés `TNG-01#(2^63 - 1 - ms)` et prouve que le premier résultat est la mesure la plus récente.
4. **Score annuel et corrélations** — vérifie à la main le calcul `59,0 / 100` de Mghogha en novembre 2026 et les corrélations de Pearson saisonnières.
5. **Repères OMS 2021** — compare moyenne annuelle (`5 µg/m³`) et P99 sur 24 h (`15 µg/m³`, rang 362 / 365).
6. **Sources publiques séparées** — résume les 31 entrées (CERNS, Amendis, Aéroport) sans les mélanger aux simulations.

---

## Option B : Démo express 4 minutes (tableau de bord hors ligne)

Ouvrez **[docs/TangerScope-Dashboard.html](../../docs/TangerScope-Dashboard.html)** avant de monter sur scène.

| Temps | Onglet & clic exact | Ce que vous dites (phrase clé) |
| :--- | :--- | :--- |
| **0:00 – 0:45** | **Bilan mensuel** → `novembre 2026`, `Mghogha` → ouvrir « Comment lire cet indice ? » | « Chaque quartier couvre 720 h et 2 880 relevés. Marshan est à 83,8 et Mghogha à 59,0 : c'est un score pédagogique pondéré par les effectifs, pas une norme sanitaire. » |
| **0:45 – 1:35** | **Stations et alertes** → `Mghogha` → filtre `Alertes uniquement` → puis `Tous les relevés` | « À 08 h 00 UTC, TNG-01 atteint 94,6 µg/m³ et 77,6 dB : alerte déclenchée. Mais la moyenne de l'heure descend à 60,45 µg/m³ — d'où la détection dès l'arrivée dans Spark Streaming. » |
| **1:35 – 2:20** | **Trafic et saisons** → `Mghogha`, ligne `Hiver` | « La corrélation trafic–bruit vaut 0,858 contre 0,595 pour les PM2,5. Attention : 0,858 ne prouve pas une causalité, car notre simulateur partage des heures de pointe programmées. » |
| **2:20 – 3:10** | **PM2,5 et OMS** → pointer `Marshan` | « Marshan a le meilleur score (83,8) et 0 alerte combinée, mais dépasse quand même les 2 repères OMS : 14,24 µg/m³ en moyenne annuelle et 105 jours > 15 µg/m³. » |
| **3:10 – 4:00** | **Sources publiques** → cliquer **Exporter CSV ↓** | « Nos 31 données réelles (CERNS, Amendis, aéroport) ont des dates et périmètres différents. Nous refusons de les mélanger aux simulations. » |

---

## Option C : Démo complète 10 minutes (avec présentation + script)

1. **Slides 1 à 6 (3 min)** : Problématique, données et architecture Big Data.
2. **Démo live terminal `run_demo.py --step 1` puis `--step 2` puis `--step 3` (2,5 min)** : Validation, pic de 08 h, clé HBase.
3. **Tableau de bord HTML (3 min)** : Suivre le tableau ci-dessus (5 onglets).
4. **Conclusion & limites (1,5 min)** : Slides 14 à 15 (reproductibilité, limites scientifiques, perspectives).

---

## Plan de secours si Docker est demandé ou indisponible

> Ne relancez **jamais** `bash live.sh` 5 minutes avant la soutenance sur un poste déjà prêt : cela ajouterait un second lot dans Kafka et `output/stream`.

Commandes **en lecture seule** à montrer si Docker tourne :

```bash
docker compose ps
docker exec namenode hdfs dfsadmin -report
docker exec namenode hdfs dfs -ls /tangerscope/stream
docker compose -f hbase/compose.yaml ps
```

Commandes **pour rejouer tout le pipeline** (sur une copie propre, sous Linux/WSL avec le cluster `hadoop-docker` actif) :

```bash
bash live.sh                 # 1. Kafka + Spark Streaming (384 lignes)
bash check-hdfs.sh           # 2. Copie + vérification octet-par-octet HDFS
bash batch.sh                # 3. Spark Batch -> Parquet (96 h / 8 j)
bash hive.sh <batch_id>      # 4. Tables externes Hive + vue monthly.sql
bash hbase.sh <hdfs_path>    # 5. Chargement et vérification Java HBase
bash year.sh                 # 6. Scénario annuel (140 160 lignes) + Spark SQL
python3 dashboard.py         # 7. Reconstruction du tableau de bord autonome
```

> **Note Windows :** Convertissez les `.sh` en fins de ligne LF avant exécution dans WSL/Git Bash et installez `tzdata` (`pip install tzdata`) si vous lancez `python -m unittest -v`.
