# Databricks notebook source
# Bronze -> Silver: ADLS CSV -> Delta

from pyspark.sql.functions import col, to_date, year, month, quarter, dayofweek, when

storage = "energydatalake83921"
key = dbutils.secrets.get(scope="energy-scope", key="adls-key")
spark.conf.set(f"fs.azure.account.key.{storage}.dfs.core.windows.net", key)

bronze_path = f"abfss://bronze@{storage}.dfs.core.windows.net/energy/energy.csv"
silver_delta_path = f"abfss://silver@{storage}.dfs.core.windows.net/delta/energy_clean"

df_raw = (spark.read
          .option("header", True)
          .option("inferSchema", True)
          .csv(bronze_path))

df = (df_raw
      .withColumn("date", to_date(col("date")))
      .withColumn("consumption_gwh", col("consumption_gwh").cast("double"))
      .withColumn("population_millions", col("population_millions").cast("double"))
      .dropna(subset=["date", "country", "consumption_gwh"])
      .withColumn("year", year("date"))
      .withColumn("month", month("date"))
      .withColumn("quarter", quarter("date"))
      .withColumn("day_of_week", dayofweek("date"))
)

df = df.withColumn(
    "season",
    when(col("month").isin([12,1,2]), "Winter")
    .when(col("month").isin([3,4,5]), "Spring")
    .when(col("month").isin([6,7,8]), "Summer")
    .otherwise("Fall")
)

(df.write
 .format("delta")
 .mode("overwrite")
 .partitionBy("year", "country")
 .save(silver_delta_path))

print("Silver Delta written to:", silver_delta_path)