# TangerScope — Démonstration

Ouvrir output/TangerScope-Dashboard.html dans un navigateur. L’instantané fonctionne sans réseau ni Docker. Seuls les liens vers les publications nécessitent Internet. Pour régénérer la page à partir des résultats fournis, exécuter python3 dashboard.py depuis le dossier du projet.

## Parcours de présentation

1. Bilan mensuel. En novembre 2026, chaque station couvre 720 heures à raison de 4 relevés par heure. Comparer les scores de Marshan et de Mghogha et ouvrir la formule sous le tableau.
2. Trafic et saisons. Sélectionner Mghogha en hiver. Dans ce scénario, la corrélation trafic–bruit (0,858) dépasse la corrélation trafic–PM2,5 (0,595). Le simulateur impose des heures de pointe communes et un effet saisonnier sur les particules.
3. Stations et alertes. Choisir Mghogha et filtrer sur les alertes. Le 1er novembre à 08 h UTC, le capteur TNG-01 dépasse les deux seuils du sujet. Les 384 lignes de ce scénario proviennent de la sortie Spark Streaming. Elles ont été archivées dans HDFS et relues dans HBase avec une clé station et horodatage inversé. La page ne consulte pas HBase en direct.
4. Sources publiques. Présenter séparément les 21 synthèses journalières de CERNS, les neuf plages annuelles d’Amendis et la mesure acoustique de l’aéroport. Les liens renvoient aux publications. Ces données ne sont pas utilisées dans les scores.

## Reproductibilité

Le scénario annuel contient 140 160 mesures simulées. Il passe directement par HDFS, Spark SQL et le catalogue Hive. Voir ANNEE.md. Le scénario Kafka de 24 heures est indépendant. Les moyennes de bruit sont arithmétiques et le pH ne suffit pas à évaluer la potabilité. Le score est expérimental. Les seuils instantanés viennent de l’exercice. La conformité aux recommandations OMS sur leurs durées de référence reste à traiter.

Sur une nouvelle machine, conserver le dossier fourni pour la démonstration. Pour rejouer le flux dans une copie distincte, déplacer output/stream hors de cette copie avant de lancer live.sh afin de ne pas mélanger les lots. Le cluster Hadoop utilisé est externe au projet. check-hdfs.sh suppose la configuration du TP dans ~/Desktop/hadoop-docker et le réseau hadoop-docker_default. Les identifiants HDFS par défaut de hive.sh et hbase.sh correspondent à la démonstration initiale. Pour un nouveau lot, passer à hive.sh l’identifiant affiché par batch.sh et à hbase.sh le chemin complet du fichier affiché par check-hdfs.sh.

Les anciennes pages de démonstration restent distinctes du tableau de bord intégré. Les consignes de démarrage du README concernent les étapes initiales du projet.

## Contrôle OMS des PM2,5

Le classeur de résultats annuel se trouve dans output/year. Lancer `python3 exposure.py` pour voir les statistiques, `python3 dashboard.py` pour reconstruire la page et `python3 -m unittest -q` pour les tests. L’archive inclut la série complète. Les règles exigent 96 créneaux distincts par jour UTC et 365 journées par station. Le 99e percentile utilise le rang supérieur de 0,99 × 365. Les comparaisons précèdent les arrondis.

Pour tester la requête Spark complémentaire, démarrer d’abord Kafka et le flux avec live.sh sur le poste de démonstration. Exécuter ensuite `bash oms.sh` depuis ce dossier. Le traitement lit les messages disponibles de tanger.sensors, affiche le signal journalier par station puis s’arrête. Pour le scénario de 08 h à 07 h 45, les huit groupes restent incomplets. Un signal journalier ne suffit pas pour comparer une année au repère du 99e percentile. Cette commande est facultative et son exécution Docker reste à valider.
