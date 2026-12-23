# Analyse annuelle de TangerScope

Depuis le dossier TangerScope, exécuter `python3 year.py` pour recréer le jeu de données simulé et le rapport SQLite hors ligne. Ouvrir `output/year/TangerYear.html`.

Pour exécuter le traitement HDFS et Spark SQL avec le catalogue Hive, conserver le cluster Hadoop et le conteneur Spark existants puis lancer `bash year.sh`. Ne pas exécuter hive.sh en parallèle car les deux traitements partagent le catalogue Derby. Le script produit d’abord le rapport local. Vérifier la mention « Spark SQL · Catalogue Hive · HDFS » sur la page actualisée pour confirmer le second calcul.

Ce scénario de test indépendant utilise 365 jours UTC, du 1er décembre 2025 au 30 novembre 2026 inclus. Il produit 140 160 mesures simulées à intervalles de 15 minutes. Il ne rejoue pas Kafka et ne modifie pas les 384 mesures de démonstration dans HBase. Chaque exécution crée une nouvelle archive annuelle HDFS. Les vues year_hourly, year_monthly et year_seasons de la base tangerscope_year utilisent le dernier lot chargé.

Les scores mensuels appliquent la formule du projet aux moyennes horaires pondérées par les effectifs. La simulation ajoute aux PM2,5 respectivement 6, 2, 0 et 3 µg/m³ en hiver, printemps, été et automne. Le trafic partage les heures de pointe des capteurs et baisse le week-end. La requête calcule les coefficients de Pearson trafic–air et trafic–bruit au sein de chaque saison et quartier. Les valeurs ne décrivent pas les conditions réelles de Tanger.
