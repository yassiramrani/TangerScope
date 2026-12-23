import json
from sensors import clean, alert


def classify(raw):
    try:
        row = clean(json.loads(raw))
    except (ValueError, TypeError):
        row = None
    if not row:
        return "invalid"
    return "alert" if alert(row) else "normal"


def main():
    from pyspark.sql import SparkSession, functions as F
    from pyspark.sql.types import StringType

    spark = SparkSession.builder.appName("TangerScope").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    classify_udf = F.udf(classify, StringType())
    source = (spark.readStream.format("kafka").option("kafka.bootstrap.servers", "kafka:9092")
              .option("subscribe", "tanger.sensors").option("startingOffsets", "earliest").load())
    events = source.selectExpr("CAST(value AS STRING) AS value").withColumn("status", classify_udf("value"))
    query = (events.writeStream.format("text").partitionBy("status")
             .option("checkpointLocation", "/data/checkpoint")
             .start("/data/stream"))
    query.awaitTermination()


if __name__ == "__main__":
    main()
