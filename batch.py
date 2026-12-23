"""Aggregate the latest TangerScope sensor archive using recorded station times."""
import json
import sys
from sensors import clean, alert


def decode(line):
    try:
        raw = json.loads(line)
    except ValueError:
        return None
    if clean(raw) is None:
        return None
    # Keep the simulator's recorded wall time irrespective of container tzdata.
    return (raw["station"], raw["district"], raw["ts"],
            float(raw["pm25"]), float(raw["noise"]), float(raw["ph"]), int(alert(raw)))


def main(src, dest):
    from pyspark.sql import SparkSession, functions as F
    spark = (SparkSession.builder.appName("TangerScope Batch")
             .config("spark.sql.shuffle.partitions", "4").getOrCreate())
    spark.sparkContext.setLogLevel("WARN")
    try:
        raw = spark.read.text(src).cache()
        parsed = raw.rdd.map(lambda row: decode(row.value)).filter(lambda row: row is not None)
        schema = "station string, district string, ts string, pm25 double, noise double, ph double, alarm int"
        readings = spark.createDataFrame(parsed, schema).cache()
        n = raw.count()
        valid = readings.count()
        if not valid or valid != n:
            raise ValueError(f"{n-valid} lignes invalides sur {n}. Vérifier les données.")
        unique = readings.distinct().cache()
        count = unique.count()
        if unique.select("station", "ts").distinct().count() != count:
            raise ValueError("Mesures contradictoires pour une même station et un même instant")
        print(f"{n} lignes, {count} mesures uniques, {n-count} doublons")
        for name, width in [("hourly", 13), ("daily", 10)]:
            result = (unique.groupBy("district", F.substring("ts", 1, width).alias("period"))
                      .agg(F.count("*").alias("samples"), F.sum("alarm").alias("alerts"),
                           *[F.round(F.avg(k), 3).alias(k+"_avg") for k in ("pm25", "noise", "ph")]))
            path = dest + "/" + name
            result.coalesce(1).write.parquet(path)
            saved = spark.read.parquet(path)
            if saved.agg(F.sum("samples")).first()[0] != count:
                raise RuntimeError("Échec du contrôle de relecture " + path)
            print(name, saved.count(), "groupes vérifiés")
            saved.orderBy("period", "district").show(8, truncate=False)
    finally:
        spark.stop()


if __name__ == "__main__":
    main(*sys.argv[1:])
