# TangerScope

Projet Big Data, EMSI Tanger. Les simulations et les données publiées restent séparées.

- [Rapport technique LaTeX (PDF)](deliverables/rapport/rapport_tangerscope.pdf) et [source LaTeX](deliverables/rapport/rapport_tangerscope.tex)
- [Présentation Beamer 16:9 (PDF)](deliverables/presentation/presentation_tangerscope.pdf) et [source LaTeX](deliverables/presentation/presentation_tangerscope.tex)
- [Guide d’équipe de zéro à la soutenance (PDF)](deliverables/guide_equipe/guide_zero_a_soutenance.pdf) et [guide précédent](docs/TangerScope-Guide-Equipe.pdf)
- [Démo interactive autonome](deliverables/demo/run_demo.py) et [scénario de démonstration](deliverables/demo/script_demonstration.md)
- [Tableau de bord autonome à télécharger et ouvrir dans un navigateur](docs/TangerScope-Dashboard.html)
- [Guide de démonstration](GUIDE.md) et [scénario annuel](ANNEE.md)

Les résultats générés et les points de reprise Docker restent hors du dépôt. Pour consulter les résultats sans Docker, utilisez le tableau de bord dans docs. Pour les régénérer, lancez le flux, puis python3 year.py et python3 dashboard.py après réception des mesures. Le parcours Spark annuel nécessite le cluster Hadoop du TP.

# TangerScope — Données publiées à Tanger

Depuis le dossier du projet, exécuter les commandes suivantes.

```bash
python3 published.py
xdg-open output/TangerSources.html
python3 -m unittest -v
```

Les trois CSV dans data/ sont des extraits numériques transcrits le 23 décembre 2026. Les liens sont conservés dans data/sources.json, le tableau de bord et chaque ligne de output/published.jsonl. Le rapport se reconstruit hors ligne à partir de ces clichés.

- Air — CERNS, tableau journalier de Tanger, du 2 au 22 décembre 2026. La page glissante change avec le temps. Ces agrégats secondaires ne sont pas des relevés bruts vérifiés station par station. La moyenne simple des 17 jours complets exclut les 2, 14, 17 et 22 décembre. Le nombre de stations varie.
- Eau — Amendis Tanger, résultats 2024, section 2. Neuf plages annuelles du réseau, sans affectation à des quartiers.
- Bruit — Étude d’impact de l’aéroport Tanger Ibn Battouta, annexe acoustique, 25 octobre 2024. Un intervalle de mesure pondéré A.

Pour rejouer les 31 entrées sur Kafka, lancer bash replay.sh. Le script lit trois messages depuis le début pour contrôle. Chaque relance ajoute un lot. Le topic tanger.published est séparé de tanger.sensors, car le classificateur Spark de la simulation exige des mesures simultanées. Ne pas joindre ces sources sur le seul nom de la ville.

## Import optionnel de mesures par station

Avec une clé personnelle de https://explore.openaq.org/ dans un terminal Bash, sans la partager dans le chat, lancer les commandes suivantes.

```bash
read -rs -p "Clé OpenAQ " OPENAQ_API_KEY
echo
export OPENAQ_API_KEY
python3 openaq_import.py
unset OPENAQ_API_KEY
```

La recherche couvre un rayon de 25 km autour de Tanger, du 2 au 23 décembre 2026 à 00 h UTC. Vérifier les coordonnées, les unités, les indicateurs de qualité et les conditions du fournisseur dans les données sources avant réutilisation. Si la recherche est vide ou échoue, le fichier précédent éventuel reste inchangé. L’import est indépendant du rapport et du rejeu. Aucun capteur OpenAQ n’est confirmé à ce stade.

---
# TangerScope — Projet Big Data 6

Observatoire de la qualité de vie à Tanger. Première étape du projet de M. Badir.
Toutes les données sont synthétiques. Les noms des quartiers servent à la démonstration.

## 1. Démonstration locale

Depuis le dossier TangerScope, avec Python 3.10+ et la base de fuseaux horaires du système, sans dépendances Python externes.

```bash
python3 -m unittest -v
python3 demo.py
xdg-open output/TangerScope.html
```

Sélectionner Mghogha, puis comparer les courbes d’air et de bruit à 8 h avec celles de Marshan. Survoler une barre pour lire la moyenne. La couleur orange repère une heure contenant au moins une alerte. Le tableau couvre tout novembre 2026, le graphique montre le premier jour uniquement.

Le générateur reproductible crée quatre stations virtuelles, un relevé groupé tous les quarts d’heure et un pic programmé à Mghogha à 8 h. Le premier pic atteint 91 µg/m³ et 80,1 dB. Les 30 alertes sont donc attendues. Pour tester une autre hypothèse, modifier la condition spike dans sensors.py et relancer la démo.

Les fichiers raw.jsonl et alerts.jsonl contiennent les observations et les alertes. Les CSV hourly, daily et monthly regroupent les mesures par quartier et période locale. La démo élimine les doublons station + instant et rejette les unités inattendues. Elle utilise les moyennes arithmétiques des mesures, y compris celles du bruit pour cet exercice. Ce calcul ne fournit pas un niveau acoustique équivalent Leq.

## 2. Règles à discuter avec l’enseignant

Une alerte exige PM2,5 > 75 µg/m³ ET bruit > 70 dB sur un même relevé. Ce sont les seuils de l’exemple du sujet. La comparaison aux recommandations OMS et à leurs durées d’exposition reste à documenter séparément.

Indice expérimental = 100 × (1 − moyenne des trois pénalités). Chaque pénalité est bornée entre 0 et 1. Sur les moyennes de la période, on utilise PM2,5 / 75, (bruit − 40) / 40 et |pH − 7| / 2. Les poids et bornes sont des choix pédagogiques. Le pH seul ne détermine pas la potabilité.

## 3. Essai Kafka et Spark Structured Streaming

Docker Compose et Internet sont nécessaires au premier lancement pour les images et les dépendances Spark. Exécuter depuis un terminal ayant accès à Docker.

```bash
bash live.sh
docker compose logs --tail=40 spark
find output/stream/status=alert -name 'part-*' -exec head -n 1 {} \;
```

Le script publie 384 messages sur tanger.sensors, à partir de 8 h le 1er novembre, avec une pause de 0,2 s par message. Spark lit depuis le début au premier démarrage, classe chaque message en normal, alert ou invalid, et écrit localement dans output/stream. Le premier téléchargement peut retarder les résultats. Attendre la création des partitions avant de vérifier les alertes. Les fichiers peuvent appartenir à root sous Linux.

Chaque lancement rejoue la simulation. Pour arrêter temporairement sans perdre le broker, utiliser docker compose stop. Pour une nouvelle expérience après docker compose down, déplacer les anciens dossiers output/checkpoint et output/stream ensemble avant de redémarrer. La démo HTML est indépendante du flux. Le traitement distribué reste à valider en exécution.

## 4. Archivage HDFS avec le cluster du TP

Le script attend les conteneurs namenode et datanode du TP. Vérifier que le DataNode est actif avant de copier les cinq fichiers de la démo dans un nouveau répertoire horodaté.

```bash
docker compose -f ~/Desktop/hadoop-docker/docker-compose.yml up -d
docker exec namenode hdfs dfsadmin -report
bash archive.sh
```

## 5. Suite du projet

1. Valider la réception Kafka et les partitions Spark. Contrôler le nombre de lignes archivées dans HDFS avec hdfs dfs -cat suivi de wc -l.
2. Importer des mesures réelles avec provenance, unités et fuseaux documentés. Vérifier la couverture OpenAQ. Conserver les simulations explicitement identifiées. Ne pas assimiler les plaintes sonores à des décibels.
3. Relier Spark à HDFS, conserver les messages bruts, normaliser les unités, dédupliquer et calculer les agrégats horaires et journaliers dans Spark. Comparer aux CSV de référence.
4. Créer les tables Hive pour l’indice mensuel et les corrélations. Prévoir plusieurs saisons et des données de trafic.
5. Charger HBase avec une clé station#horodatage_inversé à largeur fixe pour consulter la dernière mesure et l’historique. Relier le tableau de bord aux résultats distribués.
