import sys
from pathlib import Path
from pyspark.sql import SparkSession

batch = sys.argv[1]
root = "hdfs://namenode:9000/tangerscope"
spark = (SparkSession.builder.appName("TangerScope Hive")
         .config("spark.sql.warehouse.dir", root + "/warehouse")
         .config("spark.sql.shuffle.partitions", "4")
         .enableHiveSupport().getOrCreate())
spark.sparkContext.setLogLevel("WARN")
sql = spark.sql
try:
    sql("CREATE DATABASE IF NOT EXISTS tangerscope")
    totals = []
    for grain in ("hourly", "daily"):
        table = "tangerscope." + grain
        path = f"{root}/batch/{batch}/{grain}"
        sql(f"""CREATE EXTERNAL TABLE IF NOT EXISTS {table}
            (district STRING, period STRING, samples BIGINT, alerts BIGINT,
             pm25_avg DOUBLE, noise_avg DOUBLE, ph_avg DOUBLE)
            STORED AS PARQUET LOCATION '{path}'""")
        sql(f"ALTER TABLE {table} SET LOCATION '{path}'")
        spark.catalog.refreshTable(table)
        totals.append(sql(f"SELECT district, sum(samples), sum(alerts) FROM {table} GROUP BY district ORDER BY district").collect())
    if not totals[0] or totals[0] != totals[1]:
        raise ValueError("Totaux horaires et journaliers incohérents")
    query = Path("/app/monthly.sql").read_text()
    sql("CREATE OR REPLACE VIEW tangerscope.monthly AS " + query)
    sql("SHOW TABLES IN tangerscope").show(truncate=False)
    result = sql("""SELECT *, round(100.0*readings /
        (96*dayofmonth(last_day(to_date(concat(year_month,'-01'))))),2) AS coverage_pct
        FROM tangerscope.monthly ORDER BY year_month, score DESC""")
    result.show(100, truncate=False)
    print("Indice expérimental sur les relevés disponibles. Couverture calculée pour une station par quartier.")
finally:
    spark.stop()
