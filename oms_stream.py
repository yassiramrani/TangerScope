"""Optional independent Spark streaming query for complete UTC days."""
from datetime import datetime, timezone
from decimal import Decimal
import json
from sensors import clean
from exposure import daily


def parse(raw):
    try:
        row = json.loads(raw)
        if clean(row) is None:
            return
        t = datetime.fromisoformat(row["ts"]).astimezone(timezone.utc)
        if t.minute % 15 or t.second or t.microsecond:
            return
        return row["station"], str(t.date()), f'{t.hour*4+t.minute//15}={row["pm25"]}'
    except (TypeError, ValueError):
        return


def evaluate(values):
    by_slot = {}
    for pair in values:
        slot, val = pair.split("=")
        if by_slot.setdefault(int(slot), Decimal(val)) != Decimal(val):
            return "conflit"
    mean = daily(by_slot)
    if mean is None:
        return "incomplet"
    return "moyenne > 15" if mean > 15 else "moyenne <= 15"


if __name__ == "__main__":
    from pyspark.sql import SparkSession, functions as F
    spark = SparkSession.builder.appName("TangerScope PM25 UTC").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    decode = F.udf(parse,"struct<station:string,jour:string,paire:string>")
    status = F.udf(evaluate,"string")
    source = (spark.readStream.format("kafka").option("subscribe","tanger.sensors")
              .option("kafka.bootstrap.servers","kafka:9092").option("startingOffsets","earliest").load())
    slots = source.select(decode(F.col("value").cast("string")).alias("r")).select("r.*").dropna()
    days = slots.groupBy("station","jour").agg(F.collect_set("paire").alias("pairs"))
    results = days.select("station","jour",status("pairs").alias("signal"))
    (results.writeStream.outputMode("complete").format("console")
     .option("numRows",2000).option("truncate",False).trigger(availableNow=True)
     .start().awaitTermination())
