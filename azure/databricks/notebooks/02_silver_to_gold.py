# Databricks notebook source
# Silver -> Gold: Aggregations

from pyspark.sql.functions import sum as _sum, avg, min, max

storage = "energydatalake83921"
key = dbutils.secrets.get(scope="energy-scope", key="adls-key")
spark.conf.set(f"fs.azure.account.key.{storage}.dfs.core.windows.net", key)

silver_delta_path = f"abfss://silver@{storage}.dfs.core.windows.net/delta/energy_clean"
gold_monthly_path = f"abfss://gold@{storage}.dfs.core.windows.net/delta/energy_monthly"
gold_yearly_path  = f"abfss://gold@{storage}.dfs.core.windows.net/delta/energy_yearly"

df = spark.read.format("delta").load(silver_delta_path)

monthly = (df.groupBy("country","year","month")
           .agg(_sum("consumption_gwh").alias("total_consumption_gwh"),
                avg("consumption_gwh").alias("avg_daily_consumption_gwh"),
                min("consumption_gwh").alias("min_daily_consumption_gwh"),
                max("consumption_gwh").alias("max_daily_consumption_gwh")))

yearly = (df.groupBy("country","year")
          .agg(_sum("consumption_gwh").alias("total_consumption_gwh"),
               avg("consumption_gwh").alias("avg_daily_consumption_gwh")))

(monthly.write.format("delta").mode("overwrite").save(gold_monthly_path))
(yearly.write.format("delta").mode("overwrite").save(gold_yearly_path))

print("Gold monthly written to:", gold_monthly_path)
print("Gold yearly written to:", gold_yearly_path)