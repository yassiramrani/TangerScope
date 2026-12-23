import sys
from pathlib import Path
from pyspark.sql import SparkSession
from year import queries, render, OUT

spark = (SparkSession.builder.appName("TangerScope Annual")
         .config("spark.sql.warehouse.dir", "hdfs://namenode:9000/tangerscope/warehouse")
         .config("spark.sql.shuffle.partitions", "4").enableHiveSupport().getOrCreate())
spark.sparkContext.setLogLevel("WARN")
sql = spark.sql
try:
    sql("CREATE DATABASE IF NOT EXISTS tangerscope_year")
    sql("USE tangerscope_year")
    raw = spark.read.json(sys.argv[1])
    if raw.count()!=140160 or raw.select("ts","station").distinct().count()!=140160:
        raise ValueError("Archive annuelle incomplète ou dupliquée")
    path = sys.argv[1].rsplit("/",1)[0]+"/parquet"
    raw.write.parquet(path)
    sql(f"CREATE TABLE IF NOT EXISTS year_raw USING PARQUET LOCATION '{path}'")
    sql(f"ALTER TABLE year_raw SET LOCATION '{path}'")
    spark.catalog.refreshTable("year_raw")
    for name, query in queries().items():
        sql(f"CREATE OR REPLACE VIEW {name} AS "+query)
    data = {k:[r.asDict() for r in sql("SELECT * FROM "+k).collect()]
            for k in ("year_monthly","year_seasons")}
    render(data, "Spark SQL · Catalogue Hive · HDFS")
    sql("SELECT * FROM year_monthly WHERE year_month='2026-11' ORDER BY score DESC").show()
    sql("SELECT * FROM year_seasons ORDER BY district,season").show()
finally:
    spark.stop()
