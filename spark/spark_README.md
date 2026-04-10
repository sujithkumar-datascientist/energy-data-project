# ⚡ PySpark / Databricks Community Edition Implementation

Step-by-step guide covering the full **PySpark** implementation on **Databricks Community Edition**, including:

- Uploading the transformed dataset (`energy_clean.parquet`) into **Unity Catalog Volumes**
- Reading Parquet with Spark into a DataFrame (`df`)
- Performing aggregations (country totals, yearly totals, seasonal averages)
- Performing a window function example (7-day moving average)
- Writing results as **Delta Lake**
- Querying Delta from **Databricks SQL**
- Exporting a results CSV back to a Volume (for downloading)
- Exporting the notebook to this repo

> This is the "big data / Spark" version of the local Pandas + PostgreSQL pipeline.

---

## 1) Prerequisites

### 1.1 Databricks Community Edition Account
Create or login at:
https://community.cloud.databricks.com/

### 1.2 Local File Ready
You must already have (from the local pipeline):
```
data/processed/energy_clean.parquet
```
This file is produced by:
```bash
python scripts/transformation.py
```

---

## 2) Start Databricks Compute (Cluster)

1. Databricks CE → Left menu → **Compute**
2. Start an existing cluster or create one
3. Wait for status: **Running**

---

## 3) Unity Catalog Volumes — Create Storage Locations

Databricks CE upload workflow uses **Volumes** (Unity Catalog).

### 3.1 Check Available Catalogs
Create a notebook (**Workspace → New → Notebook**) and run:
```sql
%sql
SHOW CATALOGS;
```
> In our environment we used catalog: `workspace`

### 3.2 Create Schema and Volumes
```sql
%sql
USE CATALOG workspace;

CREATE SCHEMA IF NOT EXISTS energy;

CREATE VOLUME IF NOT EXISTS energy.raw;
CREATE VOLUME IF NOT EXISTS energy.processed;
```

### 3.3 Verify Volumes Exist
```sql
%sql
SHOW VOLUMES IN energy;
```
**Expected output:**
```
raw
processed
```

---

## 4) Upload `energy_clean.parquet` into the Volume

### 4.1 Upload via UI
1. Databricks → **Data** (or **Catalog**) → **Upload file**
2. Destination volume — select:
   - Catalog: `workspace`
   - Schema: `energy`
   - Volume: `raw`
3. Upload file and name it: `energy_clean.parquet`

### 4.2 Expected Final Path
After upload, the dataset is accessible at:
```
/Volumes/workspace/energy/raw/energy_clean.parquet
```

---

## 5) Read Data into Spark DataFrame (`df`)

In a Python cell:
```python
input_path = "/Volumes/workspace/energy/raw/energy_clean.parquet"
df = spark.read.parquet(input_path)

print("rows:", df.count())
print("cols:", len(df.columns))
df.printSchema()
display(df.limit(10))
```

If you get a **"path not found"** error, list the volume contents first:
```python
display(dbutils.fs.ls("/Volumes/workspace/energy/raw/"))
```

---

## 6) PySpark Deliverables (Aggregations)

### 6.1 Total Consumption by Country
```python
from pyspark.sql.functions import sum as _sum, avg, desc

country_totals = (df.groupBy("country")
                  .agg(_sum("consumption_gwh").alias("total_gwh"),
                       avg("consumption_gwh").alias("avg_daily_gwh"))
                  .orderBy(desc("total_gwh")))

display(country_totals)
```

### 6.2 Yearly Totals per Country
```python
yearly = (df.groupBy("country", "year")
          .agg(_sum("consumption_gwh").alias("total_gwh"),
               avg("consumption_gwh").alias("avg_daily_gwh"))
          .orderBy("country", "year"))

display(yearly)
```

### 6.3 Seasonal Averages
```python
seasonal = (df.groupBy("country", "season")
            .agg(avg("consumption_gwh").alias("avg_daily_gwh"))
            .orderBy("country", "season"))

display(seasonal)
```

---

## 7) Window Function Example (7-Day Moving Average)

Compute a 7-day moving average per country:
```python
from pyspark.sql.window import Window
from pyspark.sql.functions import avg as _avg, col

w7 = Window.partitionBy("country").orderBy("date").rowsBetween(-6, 0)

df_ma = (df.select("country", "date", "consumption_gwh")
         .withColumn("ma7_spark", _avg("consumption_gwh").over(w7))
         .orderBy("country", "date"))

display(df_ma.filter(col("country") == "Germany").orderBy("date"))
```

---

## 8) Write Delta Lake Output to Volume

### 8.1 Save the Cleaned Dataset as Delta
```python
delta_path = "/Volumes/workspace/energy/processed/delta/energy_clean"

(df.write
 .format("delta")
 .mode("overwrite")
 .partitionBy("year", "country")
 .save(delta_path))

print("Delta written to:", delta_path)
```

### 8.2 Verify Delta Folder Exists
```python
display(dbutils.fs.ls("/Volumes/workspace/energy/processed/delta/"))
display(dbutils.fs.ls("/Volumes/workspace/energy/processed/delta/energy_clean"))
```
You should see `_delta_log/` plus parquet part files.

---

## 9) Query Delta Using Databricks SQL

### 9.1 Why We Query Delta Directly
In our Unity Catalog environment, `CREATE TABLE ... LOCATION 'dbfs:/...'` failed with:
```
UC_FILE_SCHEME_FOR_TABLE_CREATION_NOT_SUPPORTED
```
or *"Missing cloud file system scheme"*

So we used the recommended working approach: **query Delta directly**.

### 9.2 Query Delta Directly ✅ (Works)
```sql
%sql
SELECT country, year, ROUND(SUM(consumption_gwh), 2) AS total_gwh
FROM delta.`/Volumes/workspace/energy/processed/delta/energy_clean`
GROUP BY country, year
ORDER BY country, year;
```

### 9.3 Optional — Create a Managed UC Table (CTAS Approach)
If you want a table object (not always required):
```sql
%sql
USE CATALOG workspace;
CREATE SCHEMA IF NOT EXISTS energy_demo;

CREATE OR REPLACE TABLE workspace.energy_demo.energy_clean AS
SELECT * FROM delta.`/Volumes/workspace/energy/processed/delta/energy_clean`;
```
Then query:
```sql
%sql
SELECT country, year, ROUND(SUM(consumption_gwh), 2) AS total_gwh
FROM workspace.energy_demo.energy_clean
GROUP BY country, year
ORDER BY country, year;
```

---

## 10) Export a Results CSV to a Volume (Downloadable Output)

### 10.1 Write Country Totals as a Single CSV
```python
out_csv = "/Volumes/workspace/energy/processed/exports/country_totals_csv"

(country_totals
 .coalesce(1)
 .write.mode("overwrite")
 .option("header", True)
 .csv(out_csv))

display(dbutils.fs.ls(out_csv))
```
This outputs a `part-*.csv` file inside that folder.

### 10.2 Downloading the CSV
Depending on your Databricks CE UI:

1. Navigate to **Catalog → Volumes → workspace.energy.processed → exports**
2. Find the `part-*.csv`
3. Download from the UI

If direct download is not available in the UI, keep the export and use screenshots of:
- `dbutils.fs.ls(out_csv)` listing
- The CSV file name

---

## 11) Notebook Export (Save into This Repo)

To store your work in Git:

1. Open the notebook in Databricks
2. **File → Export → Source file**
3. Save to this repo as: `spark/01_energy_pyspark.py`

Also save screenshots as proof:
| Screenshot | What to capture |
|------------|-----------------|
| Schema output | `df.printSchema()` result |
| Country totals | `display(country_totals)` |
| Moving average | `display(df_ma.filter(...))` |
| SQL on Delta | Query result from step 9.2 |
| Export folder | `dbutils.fs.ls(out_csv)` listing |

Recommended folder: `reports/screenshots/`

---

## 12) What This PySpark Implementation Demonstrates

| Concept | Implementation |
|---------|----------------|
| Reading Parquet | `spark.read.parquet(...)` |
| Distributed aggregations | `groupBy / agg` |
| Window functions | `Window.partitionBy().orderBy()` |
| Delta Lake writes | `write.format("delta").partitionBy(...)` |
| Spark SQL on Delta | `FROM delta.\`/Volumes/...\`` |
| Output export | `coalesce(1).write.csv(...)` |

---

## 13) Notes / Limitations

- Unity Catalog rules can restrict `CREATE TABLE ... LOCATION ...` depending on scheme and permissions.
- Querying Delta directly (`FROM delta.\`/Volumes/...\``) is a robust workaround and still demonstrates Lakehouse usage.
- This is a small dataset (tens of thousands of rows), but the code is fully scalable to larger datasets.
